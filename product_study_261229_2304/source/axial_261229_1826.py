"""Axial drum study. Units mm, g, s. Positive Y points away from the dial."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
import csv, json, math, time
import numpy as np
import mujoco as mj
from mechanics_261229_1643 import Mechanics, BASE, ROOT, load
from testbench_261229_1644 import Run, Monitor

PI=math.pi
TIMED=next(item for item in json.loads((ROOT/'checks/config_261229_1649.json').read_text())['configs']
           if item['name']=='pause_long')

def case(name,width=24.6,amplitude=0.,hz=18,window=(0.,.44),phase=0.,**changes):
    """Amplitude is center to peak, not end to end. Phase in degrees."""
    c=dict(TIMED,name=name,width=width,amplitude=amplitude,hz=hz,window=window,
           phase=phase,force_limit=4.,locked=amplitude==0.)
    c.update(changes)
    assert width/2+abs(amplitude)<12.55 and 0<=window[0]<window[1]<=c['dwell']-.02
    assert c['paddle'] is None and c['shape']=='capsule'
    return c

class Chamber(Mechanics):
    """Only the actual rotor extrusion is shortened. No moving guide plates."""
    def __init__(self,c,count,slide=False):
        self.sliding=slide
        super().__init__(c,count)
        assert self.m.body('wheel').id==1 and self.m.body('p0').id==4
        assert self.m.nq==count*7+3+int(slide)
        if slide:assert self.m.joint('axial').qposadr[0]==1
    def prism(self,poly,a=-12.7,b=12.7):
        if a==-12.3 and b==12.3:
            a,b=-self.c['width']/2,self.c['width']/2
        super().prism(poly,a,b)
    def drive(self):
        loc=len(self.g)
        super().drive()
        if self.sliding:
            self.g[loc]=self.g[loc].replace('<inertial','<joint name="axial" type="slide" axis="0 1 0"/><inertial',1)

class Axial(Run):
    def __init__(self,cfg,seed,init,capture=None):
        self.cfg=cfg
        self.seed=seed
        self.fixed=Chamber(cfg,len(init))
        self.moving=None if cfg['locked'] else Chamber(cfg,len(init),True)
        self.fixed.q[:]=init
        self.mon=Monitor(self.fixed)
        self.bind(self.fixed)
        self.capture=capture
        self.frames=[]
        self.departed=set()
        self.misses=self.steps=0
        self.dt=cfg['step']
        self.limit=cfg['torque']*1e9
        self.initial=math.radians(cfg['initial'])
        self.angle[0]=self.initial
        self.max_accel=cfg['shake']*9810
        self.envelope=1.
        self.freq=cfg['freq']*2*PI
        self.side=cfg['side']
        self.shake_axis=cfg['axis']
        self.settle=cfg.get('settle',.48)
        self.clear()
    def bind(self,sim):
        self.s=sim
        self.m,self.d=sim.m,sim.d
        self.angle,self.velocity=self.d.qpos,self.d.qvel
        self.mon.s=sim
    def swap(self,new):
        # Preserve free-body poses, velocity, drive phase, and solver warm start.
        old=self.s
        assert old.sliding != new.sliding
        new.d.time=old.d.time
        for attr in ['qpos','qvel','qacc_warmstart']:
            a=getattr(old.d,attr);b=getattr(new.d,attr)
            b[:]=0.
            b[0]=a[0]
            b[1+int(new.sliding):]=a[1+int(old.sliding):]
        self.bind(new)
    def clear(self):
        self.mon.reset()
        self.offset=self.tracking=self.peak=self.cap_time=self.reaction=0.
        self.low=self.high=self.lock_error=self.lock_speed=0.
        self.near=0
        self.target=0.
    def shake(self,goal):
        rel=(self.angle[0]+PI/2)%(2*PI)-PI/2
        if abs(rel)<.03:
            if abs((goal+PI)%(2*PI)-PI)<.03:
                if not hasattr(self,'t0'):self.t0=self.d.time
                target=float(self.d.time-self.t0<self.cfg['cutoff'])
            else:target=0.
        else:
            if rel<-.05 and hasattr(self,'t0'):del self.t0
            target=float(rel<0 or rel>4.45)
        self.envelope+=min(self.dt/.07,max(-self.dt/.07,target-self.envelope))
        a=max(.00001,float(self.max_accel*self.envelope))
        t=self.freq*self.d.time
        self.m.opt.gravity[2]=-9810+a*math.sin(t)
        self.m.opt.gravity[1]=a*self.side*math.cos(t)
    def profile(self,t):
        # Half-cosine fade in and fade out. Derivatives give velocity and acceleration.
        a,b=self.cfg['window']
        if t<=a or t>=b:return 0.,0.,0.
        ramp=min(.055,(b-a)*.3)
        g,d,e=1.,0.,0.
        if min(t-a,b-t)<ramp:
            k=PI/ramp
            u=min(t-a,b-t)*k
            g=.5*(1-math.cos(u))
            d=(.5 if t-a<b-t else -.5)*k*math.sin(u)
            e=.5*k*k*math.cos(u)
        w=self.cfg['hz']*2*PI
        th=w*(t-a)+math.radians(self.cfg['phase'])
        s=self.cfg['amplitude']*math.sin(th); c=self.cfg['amplitude']*math.cos(th)
        return g*s, d*s+g*w*c, (e-w*w*g)*s+2*d*w*c
    def slide_force(self):
        p,v,acc=self.profile(self.d.time-self.dwell_start)
        self.target=p
        err=p-self.angle[1]
        self.tracking=max(self.tracking,abs(err))
        # Force-limited position servo, accounting for frame acceleration and inertia.
        mass=self.m.body_mass[1]
        force=mass*(acc-self.m.opt.gravity[1])+25e6*err+57e3*(v-self.velocity[1])
        lim=self.cfg['force_limit']*1e6
        if abs(force)>=lim:self.cap_time+=self.dt
        self.d.qfrc_applied[1]=max(-lim,min(lim,force))
        self.peak=max(self.peak,min(abs(force),lim)*1e-6)
    def save(self):
        self.frames.append((self.d.time,self.angle[0],0.,self.s.q[:,:3].copy(),self.axes(),
                            self.angle[1] if self.s.sliding else 0.,self.target))
    def advance(self,goal,speed):
        self.shake(goal)
        if self.s.sliding:self.slide_force()
        w=max(-speed,min(speed,80*(goal-self.angle[0])))
        tq=min(self.limit,max(-self.limit,(w-self.velocity[0])*5e6))
        self.d.qfrc_applied[0]=tq
        mj.mj_step(self.m,self.d)
        self.steps+=1
        if self.s.sliding:
            self.low=min(self.low,self.angle[1]);self.high=max(self.high,self.angle[1])
            self.reaction=max(self.reaction,abs(self.d.qfrc_constraint[1])*1e-6)
        if self.steps%round(.001/self.dt)==0:self.mon.observe(.001)
        if self.steps%round(.005/self.dt)==0:self.departed.update(np.flatnonzero(self.s.q[:,2]<-32).tolist())
        if self.capture and self.steps%round(.005/self.dt)==0:self.save()
        return tq
    def at_inlet(self):
        self.dwell_start=self.d.time
        self.before=self.seat()
        if self.moving:self.swap(self.moving)
        self.hold(self.goal,self.cfg['dwell'])
        status=''
        if self.moving:
            self.lock_error=abs(self.angle[1])
            self.lock_speed=abs(self.velocity[1])
            if self.low-self.cfg['width']/2<=-12.55 or self.high+self.cfg['width']/2>=12.7:status='interference'
            if self.lock_error>.025 or self.lock_speed>1.:status=status or 'off_center'
            if not status:self.swap(self.fixed)
        return status
    def seat(self):
        ids=[i for i in range(self.s.count) if i not in self.departed]
        r=self.cfg['diameter']/2
        h=self.cfg['length']/2-r
        u=self.axes()
        xyz=self.s.q[:,:3]
        e=xyz[:,None,:]+np.array([-h,h])[None,:,None]*u[:,None,:]
        radii=np.hypot(e[:,:,0],e[:,:,2]).max(axis=1)+r
        idx=min(ids,key=lambda j:radii[j])
        ang=math.degrees(math.acos(min(1,abs(u[idx,1]))))
        x,y,z=xyz[idx]
        # Both ends and hence the entire rigid spherocylinder must fit the swept bore.
        margin=22.5-radii[idx]
        gap=12.70-r-np.max(abs(e[idx,:,1]))
        ready=margin>=0 and gap>=-.05 and z>0 and abs(x)<self.cfg['r']
        return dict(id=idx,angle=round(ang,3),x=round(x,3),y=round(y,3),z=round(z,3),
                    bore_mm=round(margin,4),plate_mm=round(gap,4),ready=int(ready),
                    aligned=int(ang<=6 and z<=19),high=int(z>26.28))
    def run(self,cycles):
        records=[]
        if self.capture:self.save()
        self.hold(self.initial,self.settle)
        if self.departed:raise RuntimeError('Exit before first attempt')
        for n in range(cycles):
            if len(self.departed)==self.s.count:break
            self.clear()
            self.goal=2*PI*n
            start=self.d.time
            previous=set(self.departed)
            if n:self.hold(self.goal+self.initial,.22)
            status=self.partturn(self.goal)
            self.before=self.seat()
            if not status:status=self.at_inlet()
            after=self.seat()
            load_flags=[round(t*1e3) for t in self.mon.longest]
            if not status:status=self.partturn(self.goal+PI)
            if not status:
                self.hold(self.goal+PI,.13)
                status=self.partturn(self.goal+2*PI+self.initial)
            gone=self.departed-previous
            self.misses=self.misses+1 if not gone and not status else 0
            pin=[round(t*1e3) for t in self.mon.longest]
            row=dict(variant=self.cfg['name'],seed=self.seed,cycle=n+1,start_count=self.s.count,stock=self.s.count-len(previous),
                drops=len(gone),status=status or 'complete',empty_streak=self.misses,
                pinch25_ms=pin[0],pinch50_ms=pin[1],pinch100_ms=pin[2],load50_ms=load_flags[1],
                peak_opposed_N=round(self.mon.load,4),source=self.mon.source,max_intrusion_mm=round(self.mon.worst,4),
                slide_min_mm=round(self.low,5),slide_max_mm=round(self.high,5),shoulder_mm=round(12.55-self.cfg['width']/2+self.low,4),
                rear_mm=round(12.7-self.cfg['width']/2-self.high,4),axis_force_N=round(self.peak,4),contact_y_N=round(self.reaction,4),
                saturated_ms=round(self.cap_time*1e3,3),max_path_error=round(self.tracking,5),
                recenter_mm=round(self.lock_error,6),recenter_mm_s=round(self.lock_speed,5),
                initial_id=self.before['id'],initial_angle=self.before['angle'],initial_z=self.before['z'],
                initial_ready=self.before['ready'],initial_y=self.before['y'],**after,
                seat_exited=int(after['id'] in gone),exits=' '.join(map(str,sorted(gone))),
                start=round(start,6),end=round(self.d.time,6))
            records.append(row)
            if status:break
        if self.capture:
            if self.frames[-1][0]<self.d.time-1e-7:self.save()
            t,a,l,x,u,y,p=zip(*self.frames)
            np.savez_compressed(self.capture,config=json.dumps(self.cfg),time=t,angle=a,lift=l,xyz=x,axis=u,slide=y,command=p)
        for sim in (self.fixed,self.moving):
            if sim and (sim.d.warning.number.any() or not np.isfinite(sim.d.qpos).all()):raise RuntimeError('Unstable')
        return records

def sample(params):
    cfgs,seed,n,folder,save=params
    start=load(BASE,seed)
    rows=[]
    for c in cfgs:
        cap=folder/f"{c['name']}_s{seed}_{folder.name[-11:]}.npz" if save else None
        rows.extend(Axial(c,seed,start,cap).run(n))
    return rows

def batch(configs,seeds,n,tag,cores=7,save=False):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    output=ROOT/'results'/f'{tag}_{stamp}'
    output.mkdir()
    inputs=dict(configs=configs,seeds=list(seeds),cycles=n,engine=mj.__version__,numpy=np.__version__,replay=save)
    (output/f'config_{stamp}.json').write_text(json.dumps(inputs,indent=2))
    print(output,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=cores) as pool:
        data=[row for rows in pool.map(sample,[(configs,s,n,output,save) for s in inputs['seeds']]) for row in rows]
    path=output/f'cycles_{stamp}.csv'
    with path.open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(data[0]));out.writeheader();out.writerows(data)
    assert len(list(csv.DictReader(path.open())))==len(data)
    print(len(data),'attempts in',round(time.time()-start,1),'s',flush=True)
    return output

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('config',type=Path)
    p.add_argument('tag')
    p.add_argument('--cores',type=int,default=7)
    args=p.parse_args()
    c=json.loads(args.config.read_text())
    batch(c['configs'],c['seeds'],c['cycles'],args.tag,args.cores,c['replay'])

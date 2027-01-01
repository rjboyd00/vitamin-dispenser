"""Run paired bottle starts. MuJoCo units mm, g, s. Forces divide by 1e6 and torques by 1e9."""
from mechanics_261229_1643 import BASE, Mechanics, ROOT, load, mj, np, time, json, pi, Path
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
import argparse, csv, math, os

def variants():
    guide=dict(r=4.96,seat=13.28,flare=1.85,flare_z=19.1)
    return {name:{**BASE,**opts,'name':name} for name,opts in dict(
        original={},open_drum=guide,
        offset=dict(guide,left=[[-6,0],[-6,23],[-17,36],[-21,52]],right=[[5.4,0],[5.4,28],[16,52]]),
        roof=dict(guide,left=[[-5.7,0],[-5.7,22],[-14,26],[-20,37],[-21.5,52]],
                      right=[[5.7,0],[5.7,32.8],[-3,32.8],[-3,35.5],[18,52]],paddle=None),
        wide=dict(guide,left=[[-10,0],[-10,23],[-21.5,52]],right=[[8,0],[8,23],[20,52]]),
        shelf=dict(guide,left=[[-5.7,0],[-5.7,32.5],[2,32.5],[2,35],[-21,52]],
                    right=[[6,0],[6,22],[15,27],[21,42],[21.5,52]],paddle=None),
        shallow=dict(guide,left=[[-8.5,0],[-8.5,22],[-19,29],[-21,52]],
                     right=[[6.5,0],[6.5,30],[12,52]],paddle=[[-14,41],[-11,41],[-11,43],[-14,46]]),
        ).items()}

class Monitor:
    def __init__(self, sim):
        self.s=sim
        self.ids=sim.m.geom_bodyid
        self.g=sim.pill_geom
        self.drives=np.nonzero((self.ids==1)|(self.ids==2))[0]
        self.reset()
    def reset(self):
        self.consecutive={}
        self.longest=[0.,0.,0.]
        self.load=0.
        self.source=''
        self.worst=0.
        self.tracking=0.
    def observe(self,dt):
        d=self.s.d
        if not d.ncon:
            self.consecutive={}
            return
        ct=d.contact
        # Elliptic cone. First constraint entry at each contact is normal force.
        adr=ct.efc_address
        loads=d.efc_force[adr]
        self.worst=max(self.worst,-float(ct.dist.min()))
        # Sum the force vector per opposing body. This reduces sensitivity to a
        # single physical contact splitting across neighboring convex patches.
        if loads.max()<.025e6:
            self.consecutive={}
            return
        strong=np.flatnonzero((loads>=.004e6)&(adr>=0))
        bodies=self.ids[ct.geom[strong]]
        seen={}
        for b,i in zip(bodies,strong):
            if min(b) not in (1,2):continue
            for j in (0,1):
                if b[j]>=4:seen.setdefault(b[j],{})
        now={}
        if seen:
            for b,i in zip(bodies,strong):
                for j in (0,1):
                    if b[j] not in seen:continue
                    forces=seen[b[j]]
                    k=b[1-j]
                    force=ct.frame[i,:3]*((1 if j==1 else -1)*loads[i]*1e-6)
                    forces[k]=forces.get(k,0)+force
        for pill,forces in seen.items():
            cons=[]
            for body,vector in forces.items():
                mag=float(np.linalg.norm(vector))
                if mag>=.25:cons.append((body,vector/mag,mag))
            top=0.
            for a,u,p in cons:
                if a not in (1,2):continue
                for b,v,q in cons:
                    if a!=b and u@v < -.5 and min(p,q)>top:
                        top=min(p,q)
                        if top>self.load:
                            self.load=top
                            self.source=('rotor' if a==1 else 'paddle')+'_'+('frame' if b==0 else 'pill' if b>=4 else 'moving')
            for i,threshold in enumerate((.25,.5,1.0)):
                if top>=threshold:
                    k=(pill,i)
                    now[k]=self.consecutive.get(k,0.)+dt
                    self.longest[i]=max(self.longest[i],now[k])
        self.consecutive=now

class Run:
    def __init__(self,cfg,seed,init,capture=None):
        self.cfg=cfg
        self.seed=seed
        self.s=Mechanics(cfg,len(init))
        self.s.q[:]=init
        self.d=self.s.d
        self.m=self.s.m
        self.mon=Monitor(self.s)
        self.capture=capture
        self.frames=[]
        self.departed=set()
        self.misses=0
        self.steps=0
        self.dt=cfg['step']
        self.limit=cfg['torque']*1e9
        self.angle=self.d.qpos
        self.velocity=self.d.qvel
        self.initial=math.radians(cfg.get('initial',0))
        self.angle[0]=self.initial
        if cfg['paddle']:
            self.angle[1]=3*(math.cos(self.initial+pi/3)-.5)
            self.angle[2]=3*math.sin(self.initial+pi/3)-2.59807621
        self.accel=cfg.get('shake',0)*9810
        self.freq=cfg.get('freq',22)*2*pi
        self.side=cfg.get('side',.65)
        self.settle=cfg.get('settle',.48)
        self.shake_axis=cfg.get('axis',0)
        self.trough=0
    def axes(self):
        w,x,y,z=self.s.q[:,3:].T
        return np.column_stack([2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)])
    def save(self):
        self.frames.append((self.d.time,self.angle[0],self.angle[1],self.s.q[:,:3].copy(),self.axes()))
    def advance(self,goal,speed):
        dt=self.dt
        if self.accel:
            t=self.freq*self.d.time
            self.m.opt.gravity[2]=-9810+self.accel*math.sin(t)
            self.m.opt.gravity[self.shake_axis]=self.accel*self.side*math.cos(t)
        delta=goal-self.angle[0]
        w=max(-speed,min(speed,80*delta))
        torque=min(self.limit,max(-self.limit,(w-self.velocity[0])*5e6))
        self.d.qfrc_applied[0]=torque
        mj.mj_step(self.m,self.d)
        self.steps+=1
        if self.steps%max(1,round(.001/dt))==0:
            self.mon.observe(.001)
            diff=abs(self.angle[1]-3*(math.cos(self.angle[0]+pi/3)-.5))
            if self.cfg['paddle']:self.mon.tracking=max(self.mon.tracking,diff)
        if self.steps%max(1,round(.005/dt))==0:
            self.departed.update(np.flatnonzero(self.s.q[:,2]<-32).tolist())
        if self.capture and self.steps%max(1,round(.01/dt))==0:
            self.frames.append((self.d.time,self.angle[0],self.angle[1],self.s.q[:,:3].copy(),self.axes()))
        return torque
    def hold(self,goal,dur):
        for _ in range(round(dur/self.dt)):self.advance(goal,4.2)
    def partturn(self,goal):
        start=self.d.time
        speed=self.cfg['omega']
        block=round(.2/self.dt)
        window=[]
        capped=0
        for i in range(round((abs(goal-self.angle[0])/speed+1.1)/self.dt)):
            tq=self.advance(goal,speed)
            t=self.angle[0]
            capped+=tq>=self.limit*.9
            window.append((t,capped))
            if len(window)>block:
                last,cnt=window[-block-1]
                if t-last<math.radians(2) and capped-cnt>=.9*block:
                    return 'stall'
            if abs(goal-t)<.002 and abs(self.velocity[0])<.3:return ''
        return 'timeout'
    def run(self,cycles):
        records=[]
        if self.capture:self.save()
        self.hold(self.initial,self.settle)
        opening=self.angle[0]-self.initial
        for n in range(cycles):
            self.mon.reset()
            t0=self.d.time
            if n:self.hold(2*pi*n+self.initial,.22)
            active=np.array([i for i in range(self.s.count) if i not in self.departed])
            if len(active)==0:break
            h=self.s.q[active,2]
            lowest=active[h.argmin()]
            signed=self.d.xmat[-self.s.count+lowest,5]
            yaw=math.degrees(math.acos(min(1,abs(signed))))
            depth=float(h.min())
            previous=len(self.departed)
            seat_deg=yaw
            seat_z=depth
            status=''
            if self.initial<0 and self.cfg.get('dwell',0):
                status=self.partturn(2*pi*n)
                if not status:self.hold(2*pi*n,self.cfg['dwell'])
            if self.initial<0 and self.cfg.get('dwell',0) and not status:
                seat=active[self.s.q[active,2].argmin()]
                seat_deg=math.degrees(math.acos(min(1,abs(self.axes()[seat,1]))))
                seat_z=self.s.q[seat,2]
            if not status:status=self.partturn(pi*(2*n+1))
            if not status:
                self.hold(pi*(2*n+1),.13)
                status=self.partturn(2*pi*(n+1)+self.initial)
            drops=len(self.departed)-previous
            self.misses=self.misses+1 if not drops and not status else 0
            durations=[round(t*1000,2) for t in self.mon.longest]
            records.append(dict(variant=self.cfg['name'],seed=self.seed,cycle=n+1,start_count=self.s.count,
                stock=len(active),drops=drops,status=status or 'complete',empty_streak=self.misses,angle=round(math.degrees(self.angle[0]-2*pi*n-self.initial),3),initial_error_deg=round(math.degrees(opening),4),
                pinch25_ms=durations[0],pinch50_ms=durations[1],pinch100_ms=durations[2],max_opposed_N=round(self.mon.load,4),source=self.mon.source,
                max_intrusion_mm=round(self.mon.worst,4),link_error_mm=round(self.mon.tracking,4),low_z=round(depth,2),low_axis_deg=round(yaw,2),seat_deg=round(seat_deg,2),seat_z=round(seat_z,2),
                start=round(t0,5),end=round(self.d.time,5)))
            if status:break
        if self.capture:
            if self.frames[-1][0]<self.d.time-1e-7:self.save()
            t,a,l,x,u=zip(*self.frames)
            np.savez_compressed(self.capture,config=json.dumps(self.cfg),time=t,angle=a,lift=l,xyz=x,axis=u)
        if self.d.warning.number.any() or not np.isfinite(self.d.qpos).all():raise RuntimeError('MuJoCo instability')
        return records

def trial(job):
    configs,seed,n,folder,replay=job
    packs={}
    allrows=[]
    for c in configs:
        key=tuple(c.get(k) for k in ('shape','diameter','length','mass','thickness','fill','mu','step'))
        if key not in packs:packs[key]=load(c,seed)
        cap=folder/f"{c['name']}_s{seed}_{folder.name[-11:]}.npz" if replay else None
        sim=Run(c,seed,packs[key],cap)
        rows=sim.run(n)
        allrows.extend(rows)
    return allrows

def batch(configs,seeds,cycles,tag,workers=6,replay=False):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/'results'/f'{tag}_{stamp}'
    folder.mkdir()
    (folder/f'config_{stamp}.json').write_text(json.dumps(dict(seeds=seeds,cycles=cycles,configs=configs,engine=mj.__version__,numpy=np.__version__),indent=2))
    print(folder,flush=True)
    start=time.time()
    data=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for rows in pool.map(trial,[(configs,s,cycles,folder,replay) for s in seeds]):
            data.extend(rows)
            print('seed',rows[0]['seed'],'n',rows[0]['start_count'],' '.join(c['name']+'='+''.join(('X' if r['status']!='complete' else str(r['drops']))+('!' if r['pinch50_ms']>=10 else '') for r in rows if r['variant']==c['name']) for c in configs),round(time.time()-start,1),flush=True)
    destination=folder/f'cycles_{stamp}.csv'
    with destination.open('x',newline='') as output:
        writer=csv.DictWriter(output,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    saved=list(csv.DictReader(destination.open()))
    assert len(data)==len(saved)>0
    print('Saved',destination,len(saved),'rows',flush=True)
    return folder
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--file',type=Path)
    p.add_argument('--names',nargs='+',default=['original'])
    p.add_argument('--cycles',type=int,default=4)
    p.add_argument('--start',type=int,default=1)
    p.add_argument('--count',type=int,default=8)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    configs=json.loads(a.file.read_text())['configs'] if a.file else [variants()[name] for name in a.names]
    batch(configs,list(range(a.start,a.start+a.count)),a.cycles,a.tag,a.workers,a.record)

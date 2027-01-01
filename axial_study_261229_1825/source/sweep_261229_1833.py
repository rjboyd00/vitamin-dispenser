"""A spring-like transverse blade with force-limited drive during the inlet dwell."""
from axial_261229_1826 import (Chamber, Axial, ROOT, BASE, load, case, mj, np,
    math, PI, datetime, csv, json, time, ProcessPoolExecutor)

def blade(side='left',end=-3.5,start=.075,dur=.16,limit=.12,bottom=22.7):
    # X is the cross-feed direction. Y is the shaft axis. All times in seconds.
    direction=1 if side=='left' else -1
    home=-8.2-9.8/6*(bottom+1.6-22)-.65 if direction==1 else 6.35
    assert 22.2<=bottom<=26.3 and start+dur*2+.02<=.51
    assert -7<=end<=4.5 and direction*(end-home)>0
    return dict(home=home,end=end,start=start,dur=dur,limit=limit,bottom=bottom)

class BladeChamber(Chamber):
    def drive(self):
        super().drive()
        b=self.c['blade']
        pin=self.g.pop()
        assert 'name="arm"' in self.g[-1] and 'name="pin"' in pin
        self.g[-1]=self.g[-1].replace('axis="0 0 1"','axis="1 0 0"')
        sign=1 if b['end']>b['home'] else -1
        tip,z=b['home'],b['bottom']+.8
        arc=[(tip+sign*.8*(math.cos(t)-1),z+.8*math.sin(t)) for t in np.linspace(-PI/2,PI/2,13)]
        back=tip-sign*23
        self.prism([(back,z-.8),*arc,(back,z+.8)],-12.25,12.25)
        self.g.append(pin.replace('axis="1 0 0"','axis="0 0 1"'))

def smooth(t,dur):
    u=min(1.,max(0.,t/dur))
    return (u**3*(10-15*u+6*u**2),30*u**2*(1-u)**2/dur,60*u*(1-u)*(1-2*u)/dur**2)

class SweepRun(Axial):
    def __init__(self,cfg,seed,init,capture=None):
        self.b=cfg.get('blade')
        self.extras=[]
        super().__init__(cfg,seed,init,capture)
        if self.b:
            self.moving=BladeChamber(cfg,len(init),not cfg['locked'])
            m=self.moving.m
            self.wiper=1+int(self.moving.sliding)
            assert m.body('arm').id==2 and m.jnt_qposadr[m.body_jntadr[2]]==self.wiper
            self.geom,=np.flatnonzero(m.geom_bodyid==2)
            self.travel=self.b['end']-self.b['home']
            self.sign=1 if self.travel>0 else -1
        for sim in (self.fixed,self.moving):
            if sim is None:continue
            if 'contact' in cfg:sim.m.geom_solref[:,0]=cfg['contact']
            if 'rolling' in cfg:
                sim.m.geom_condim[:]=6
                sim.m.geom_friction[:,1:]=[.05,cfg['rolling']]
    def bind(self,sim):
        super().bind(sim)
        self.mon.ids=sim.m.geom_bodyid
    def swap(self,new):
        # Clear the inactive, mass-balanced placeholder joints at each hand-off.
        old=self.s
        new.d.time=old.d.time
        for attr,cols in [('qpos',7),('qvel',6),('qacc_warmstart',6)]:
            a=getattr(old.d,attr); b=getattr(new.d,attr)
            b[:]=0.
            b[0]=a[0]
            b[-cols*old.count:]=a[-cols*old.count:]
        self.bind(new)
    def _reset(self):
        super().clear()
        self.opp={}
        self.e=dict(stroke_mm=0.,blade_cap_ms=0.,blade_peak_N=0.,blade_return_mm=0.,
                    blade_speed_end=0.,blade_contact_ms=0,blade_opp_N=0.,blade_opp50mN_ms=0,
                    blade_contact_N=0.,blade_error_mm=0.,blade_block=0)
    def shake(self,goal):
        super().shake(goal)
        if self.b and self.s is self.moving:
            b=self.b
            j=self.wiper
            t=self.d.time-self.dwell_start-b['start']
            u,v,a=smooth(t,b['dur'])
            x,y,z=smooth(t-b['dur']-.02,b['dur'])
            err=self.travel*(u-x)-self.angle[j]
            force=4.1*self.travel*(a-z)+45000*err+800*(self.travel*(v-y)-self.velocity[j])
            cap=b['limit']*1e6
            if abs(force)>=cap:self.e['blade_cap_ms']+=self.dt*1000
            self.d.qfrc_applied[j]=max(-cap,min(cap,force))
            self.e['blade_error_mm']=max(self.e['blade_error_mm'],abs(err))
            self.e['blade_peak_N']=max(self.e['blade_peak_N'],abs(self.d.qfrc_applied[j])*1e-6)
    def blade_loads(self):
        # Sample positive normal forces. Compare each pill's summed blade force
        # to forces from each other body in directions more than 120 deg apart.
        ct=self.d.contact
        ids=np.flatnonzero(np.any(ct.geom==self.geom,axis=1)&(ct.efc_address>=0))
        if not len(ids):
            self.opp={}
            return
        forces={}
        for i in ids:
            a,b=self.mon.ids[ct.geom[i]]
            pill=max(a,b)
            assert pill>=4
            forces[pill]={}
        for i in np.flatnonzero(ct.efc_address>=0):
            a,b=self.mon.ids[ct.geom[i]]
            if a not in forces and b not in forces:continue
            vec=ct.frame[i,:3]*self.d.efc_force[ct.efc_address[i]]*1e-6
            if a in forces:forces[a][b]=forces[a].get(b,0)-vec
            if b in forces:forces[b][a]=forces[b].get(a,0)+vec
        now={}
        for pill,row in forces.items():
            u=row[2]
            p=np.linalg.norm(u)
            self.e['blade_contact_N']=max(self.e['blade_contact_N'],p)
            for k,w in row.items():
                if k==2:continue
                q=np.linalg.norm(w)
                if u@w<-.5*p*q:
                    self.e['blade_opp_N']=max(self.e['blade_opp_N'],min(p,q))
                    if min(p,q)>=.05:
                        now[pill]=self.opp.get(pill,0)+1
                        self.e['blade_opp50mN_ms']=max(self.e['blade_opp50mN_ms'],now[pill])
        self.opp=now
        self.e['blade_contact_ms']+=1
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.b and self.s is self.moving:
            self.e['stroke_mm']=max(self.e['stroke_mm'],self.sign*self.angle[self.wiper])
            if self.steps%round(.001/self.dt)==0:self.blade_loads()
        return tq
    def at_inlet(self):
        self.dwell_start=self.d.time
        self.before=self.seat()
        if self.moving:self.swap(self.moving)
        self.hold(self.goal,self.cfg['dwell'])
        if self.b:
            j=self.wiper
            self.e['blade_return_mm']=abs(self.angle[j])
            self.e['blade_speed_end']=abs(self.velocity[j])
            if self.e['blade_return_mm']>.15 or self.e['blade_speed_end']>3:
                self.e['blade_block']=1
                return 'blade_block'
            tip=self.b['home']+self.sign*self.e['stroke_mm']
            if not -8.2<tip<5.7 and self.e['stroke_mm']>abs(self.travel):return 'interference'
        if self.s.sliding:
            self.lock_error=abs(self.angle[1])
            self.lock_speed=abs(self.velocity[1])
            if self.low-self.cfg['width']/2<=-12.55 or self.high+self.cfg['width']/2>=12.7:return 'interference'
            if self.lock_error>.025 or self.lock_speed>1.:return 'off_center'
        if self.moving:self.swap(self.fixed)
        return ''
    def save(self):
        super().save()
        # In a replay of this module the legacy 'lift' field is blade X travel.
        if self.b and self.s is self.moving:
            f=list(self.frames[-1]); f[2]=float(self.angle[self.wiper]); self.frames[-1]=tuple(f)
    def clear(self):
        if hasattr(self,'e'):self.extras.append(self.e)
        self._reset()
    def run(self,cycles):
        rows=super().run(cycles)
        self.extras.append(self.e)
        assert len(self.extras)==len(rows)+1
        for r,extra in zip(rows,self.extras[1:]):
            r.update({k:round(float(v),6) for k,v in extra.items()})
        return rows

def sample(args):
    cfgs,seed,n,folder,save=args
    start=load(BASE,seed)
    rows=[]
    for c in cfgs:
        cap=folder/f"{c['name']}_s{seed}_{folder.name[-11:]}.npz" if save else None
        rows.extend(SweepRun(c,seed,start,cap).run(n))
    return rows

def batch(configs,seeds,n,tag,cores=9,save=False):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    output=ROOT/'results'/f'{tag}_{stamp}'
    output.mkdir()
    inputs=dict(configs=configs,seeds=list(seeds),cycles=n,engine=mj.__version__,numpy=np.__version__,replay=save)
    (output/f'config_{stamp}.json').write_text(json.dumps(inputs,indent=2))
    print(output,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=cores) as pool:
        data=[row for rows in pool.map(sample,[(configs,s,n,output,save) for s in inputs['seeds']]) for row in rows]
    with (output/f'cycles_{stamp}.csv').open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(data[0]));out.writeheader();out.writerows(data)
    print(len(data),'attempts in',round(time.time()-start,1),'s',flush=True)
    return output

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser()
    p.add_argument('config',type=Path)
    p.add_argument('tag')
    p.add_argument('--cores',type=int,default=9)
    args=p.parse_args()
    c=json.loads(args.config.read_text())
    batch(c['configs'],c['seeds'],c['cycles'],args.tag,args.cores,c['replay'])

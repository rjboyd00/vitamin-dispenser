"""Paired, full-bottle runs. Positions are in mm, mass g, and time s."""
from geometry_261229_2029 import design,PILLS,ARMS,Fixture,Bottle,mj,np,ROOT
from axial_261229_1826 import Axial,Monitor
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
import math,time,hashlib,json,csv,sys

def orientations(q):
    out=np.empty((len(q),9))
    for i,quat in enumerate(q[:,3:]):mj.mju_quat2Mat(out[i],quat)
    return out.reshape(-1,3,3)

class Trial(Axial):
    """Retain the earlier hinge, shaker, and opposed-force monitor. No slide or blade."""
    def __init__(self,c,init,seed,capture=False):
        self.cfg=c
        self.seed=seed
        self.s=Fixture(c,len(init))
        self.s.q[:]=init
        self.mon=Monitor(self.s)
        self.bind(self.s)
        self.capture=capture
        self.frames=[]
        self.steps=0
        self.departed=set()
        self.dt=c['step']
        self.limit=c['torque']*1e9
        self.initial=math.radians(c['initial'])
        self.angle[0]=self.initial
        self.max_accel=c['shake']*9810
        self.envelope=1.
        self.freq=c['freq']*2*math.pi
        self.side=c['side']
        self.startsig=hashlib.sha256(init.tobytes()).hexdigest()
        mj.mj_forward(self.m,self.d)
        self.initial_overlap=max(0.,float(-self.d.contact.dist.min(initial=0)))
        assert self.initial_overlap<.25,(c['pill'],seed,self.initial_overlap)
    def save(self):
        self.frames.append((self.d.time,self.angle[0],self.s.q[:,:3].copy(),orientations(self.s.q)))
    def radial(self):
        # Track the smallest upper bound on radial reach, in 256 directions.
        indices=[i for i in range(self.s.count) if i not in self.departed]
        c=self.cfg
        xyz=self.s.q[indices,:3]
        mats=orientations(self.s.q[indices])
        r=c['diameter']/2
        h=c['length']/2
        t=np.arange(256)*math.pi/128
        dirs=np.column_stack((np.cos(t),np.zeros(len(t)),np.sin(t)))
        u=dirs@mats
        if c['shape']=='round':
            span=h*abs(u[:,:,2])+r*np.hypot(u[:,:,0],u[:,:,1])
        elif c['shape']=='capsule':span=r+(h-r)*abs(u[:,:,2])
        else:span=np.linalg.norm(u*np.array([r,c['thickness']/2,h]),axis=2)
        bound=(xyz@dirs.T+span).max(axis=1)/math.cos(math.pi/256)
        i=bound.argmin()
        align=abs(mats[i,2,2] if c['shape']=='round' else mats[i,1,2])
        return dict(candidate=indices[i],margin_mm=round(22.5-bound[i],4),
                    center_z=round(xyz[i,2],3),axis_error_deg=round(math.degrees(math.acos(min(1.,align))),3))
    def run(self,n,after_step=None):
        if self.capture:self.save()
        self.hold(self.initial,.48)
        assert not self.departed
        out=[]
        for i in range(n):
            self.mon.reset()
            goal=i*math.tau
            start=self.d.time
            previous=set(self.departed)
            if i:self.hold(goal+self.initial,.22)
            status=self.partturn(goal)
            approach=self.d.time
            sig=hashlib.sha256(b''.join(a.tobytes() for a in [self.d.qpos,self.d.qvel,self.d.qacc_warmstart,np.array([self.d.time,self.envelope,getattr(self,'t0',0.)])])).hexdigest()
            if i==0 and after_step:
                assert abs(self.dt/after_step-round(self.dt/after_step))<1e-8
                self.steps*=round(self.dt/after_step)
                self.dt=after_step
                self.m.opt.timestep=after_step
            if not status:self.hold(goal,self.cfg['dwell'])
            at_load=self.radial()
            load_ms=round(self.mon.longest[1]*1000)
            if not status:status=self.partturn(goal+math.pi)
            if not status:
                self.hold(goal+math.pi,.13)
                status=self.partturn(goal+math.tau+self.initial)
            exited=self.departed-previous
            row=dict(pill=self.cfg['pill'],design=self.cfg['name'],seed=self.seed,turn=i+1,
                pieces=self.s.count,stock=self.s.count-len(previous),drops=len(exited),status=status or 'complete',
                exits=' '.join(map(str,sorted(exited))),pinch_ms=round(self.mon.longest[1]*1000),
                light_ms=round(self.mon.longest[0]*1000),heavy_ms=round(self.mon.longest[2]*1000),
                dwell_pinch_ms=load_ms,peak_opposed_N=round(self.mon.load,4),max_overlap_mm=round(self.mon.worst,4),
                initial_overlap_mm=round(self.initial_overlap,5),start=round(start,6),pause=round(approach,6),
                end=round(self.d.time,6),start_signature=self.startsig,pause_signature=sig,
                start_step=self.cfg['step'],turn_step=self.dt,**at_load)
            out.append(row)
            if status or len(self.departed)==self.s.count:break
        assert not self.d.warning.number.any() and np.isfinite(self.d.qpos).all()
        return out
    def export(self,path,rows):
        if self.frames[-1][0]<self.d.time-1e-7:self.save()
        t,a,x,r=zip(*self.frames)
        np.savez_compressed(path,config=json.dumps(self.cfg),time=t,angle=a,xyz=x,rot=r,
            seed=self.seed,status=rows[-1]['status'],drops=sum(u['drops'] for u in rows),
            pinch_ms=max(u['pinch_ms'] for u in rows))
def sample(args):
    configs,seed,n,folder,capture,pack_step,after=args
    c=dict(configs[0],step=pack_step)
    init=Bottle(c).pack(seed)
    rows=[]
    for cfg in configs:
        assert cfg['pill']==c['pill']
        sim=Trial(cfg,init,seed,capture)
        rs=sim.run(n,after)
        rows.extend(rs)
        if capture:sim.export(folder/f"{cfg['pill']}_{cfg['name']}_s{seed}_{folder.name[-11:]}.npz",rs)
    return rows
def batch(groups,seeds,n,tag,cores=10,capture=False,pack_step=.00025,after=None):
    start=time.time()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    path=ROOT/'results'/f'{tag}_{stamp}'
    path.mkdir()
    settings=dict(configs=groups,seeds=list(seeds),turns=n,after=after,pack_step=pack_step,
                  capture=capture,engine=mj.__version__,numpy=np.__version__,python=sys.version.split()[0])
    (path/f'config_{stamp}.json').write_text(json.dumps(settings,indent=2))
    print(path,flush=True)
    args=[(cs,s,n,path,capture,pack_step,after) for s in seeds for cs in groups]
    with ProcessPoolExecutor(max_workers=cores) as pool:
        rows=[r for rs in pool.map(sample,args) for r in rs]
    with (path/f'cycles_{stamp}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(len(rows),'turns',round(time.time()-start,1),'seconds',flush=True)
    return path
if __name__=='__main__':
    if sys.argv[1]=='screen':
        batch([[design(p,a) for a in ARMS] for p in PILLS],range(1101,1113),1,'screen',11)
    elif sys.argv[1]=='demo':
        batch([[design(p,a) for a in ['reference','rails']] for p in PILLS],[1101],1,'demo',4,True)
    else:
        cfg=json.loads(Path(sys.argv[1]).read_text())
        batch(cfg['configs'],cfg['seeds'],cfg['turns'],sys.argv[2],10,cfg['capture'],cfg['pack_step'],cfg['after'])

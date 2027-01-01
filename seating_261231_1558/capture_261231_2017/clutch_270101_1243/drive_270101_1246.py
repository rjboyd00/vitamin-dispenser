"""Paired, sensor-actuated drum control. Compare the same physics and the same initial configurations."""
from pathlib import Path
import sys,subprocess,ctypes as ct,math,gzip,csv,hashlib
from dataclasses import dataclass
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'interlock_270101_1227'))
sys.path.insert(0,str(D.parent/'throat_270101_1212'))
from check_270101_1217 import Study, Scene, mj, np, seed, decode, score, lib, PANEL, active, run, ThreadPoolExecutor, time
M=Path(mj.__file__).parent
source=D/'coupled_270101_1245.cpp'
binary=source.with_suffix('.dylib')
if not binary.exists():
    subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),str(source),
                    str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(binary)],check=True)
assert binary.stat().st_mtime>=source.stat().st_mtime
dyn=ct.CDLL(str(binary)).simulate
dyn.argtypes=run.argtypes+[ct.c_void_p]*4
dyn.restype=ct.c_int

@dataclass(frozen=True)
class Control:
    name:str
    trigger:int=0
    early:int=0
    preload:int=0
    tries:int=0
    wiggle:float=0.
    coast:float=0.
    cutoff:float=3.30
    sides:bool=False
    cap:float=0.
    inertia:float=425.
    mass:float=12.
    consecutive:int=1
    pulse:int=0
    lag:float=0.
    fraction:float=.55
legacy=Control('original')
guard=Control('guard')
reopen=Control('reopen',tries=2)
rock=Control('rock',tries=2,wiggle=6)
signal=Control('signal',1,0,0,2,6,.07)
ready=Control('ready',1,1,0,2,6,.07)
stage=Control('stage',1,1,1,2,6,.07)
arms=[legacy,guard,reopen,rock,signal,ready,stage]

class Clock:
    def __init__(self,base,t):
        self.base=base
        self.t=t
    def __getattr__(self,k):return getattr(self.base,k)
    def drive(self):
        v=self.base.drive()
        v[-2]=self.t/100
        return v

class Trial:
    def __init__(self,s,i,l,r,us,stress,offset=70000000):
        self.s=s
        self.base=s.design
        self.key=offset+seed(i,l,r)
        self.load=l
        self.start=s.launch(self.key,l)
        self.noise=np.zeros((401,4))
        rng=np.random.default_rng(8201001+self.key)
        self.bias=rng.normal(size=2)
        self.dx,self.dz=rng.normal(size=2)
        self.delay=int(rng.integers(0,3))
        if stress==0:self.bias*=0;self.dx=self.dz=self.delay=0
        else:
            # Assumed error scenarios. One fixed alignment error per trial, read noise and 20 ms bursts.
            self.bias*=.045*stress
            self.dx*=.08*stress;self.dz*=.06*stress
            self.noise[:,:2]=self.bias+rng.normal(size=(401,2))*.015*stress
            for j in (2,3):
                hits=np.where(rng.random(400)<.001*stress)[0]
                signs=rng.choice([-1,1],len(hits))
                for t,a in zip(hits,signs):self.noise[t:t+2,j]=a
        self.meta=dict(case=i,shape=lib.cases[i]['shape'],load=l,rep=r,us=us,seed=self.key,
           pose=hashlib.sha256(self.start.tobytes()).hexdigest()[:16],stress=stress,
           delay=self.delay,dx=self.dx,dz=self.dz,left_bias=self.bias[0],right_bias=self.bias[1])
    def motion(self,c):
        s=self.s;m=s.model;d=s.data
        mj.mj_resetData(m,d)
        d.qpos[-s.n*7:]=self.start.reshape(-1)
        cfg=np.array([c!=legacy,c.trigger,c.early,c.preload,c.tries,c.wiggle,c.coast,self.delay,self.dx,self.dz,c.cutoff,c.sides,
                      c.cap,c.inertia,c.mass,c.consecutive,c.pulse,c.lag,c.fraction],float)
        steps=round((2.66 if c==legacy else 3.42)/s.dt)
        stride=round(.01/s.dt)
        assert steps%stride==0
        x=np.empty((steps//stride+1,m.nq));st=np.zeros(10+2*s.n)
        ev=np.zeros((401,10));status=np.zeros(32)
        signals=[x,st,cfg,self.noise,ev,status]
        result=dyn(m._address,d._address,s.n,steps,stride,*self.base.drive(),*[v.ctypes.data for v in signals])
        x=x[:int(st[-1])]
        assert result<0 or (len(x)==result and result==status[5]+1)
        assert np.array_equal(x[0,-s.n*7:],self.start.ravel())
        self.arrays=x,st,ev,status
        return result if result<0 else 0
    def inspect(self,c):
        s=self.s
        code=self.motion(c)
        x,st,ev,status=self.arrays
        due,seen,attempt,turn,first,done,end=map(int,status[:7])
        event=turn if turn>=0 else due
        s.design=Clock(self.base,event)
        try: y=decode(score(s,code,x,st))
        finally:s.design=self.base
        if c==legacy:
            result,poses,data=Scene.motion(s,self.key,self.load)
            assert np.array_equal(x,poses) and code==result and np.array_equal(st,data),self.meta
        resolved=y['outcome']!='numerical'
        held=bool(resolved and turn<0)
        if held:
            assert not y['success']
            y.update(stall=False,motor_pause=False,motor_resumed=False,stopped=True,
                outcome='premature_exit' if y['exits'] else ('no_signal' if seen<0 else 'inhibit'))
        if not resolved:assert not y['success']
        marker='none' if first<0 else 'turn' if turn==first else 'interruption'
        gap=status[9] if turn>=0 else ''
        sig=hashlib.sha256(x[:min(161,len(x))].tobytes()).hexdigest()[:16]
        return dict(**self.meta,arm=c.name,first=first,decision=marker,seen=seen,attempt=attempt,
           turn=turn,end=end,unresolved=not resolved,inhibit=held,gap_turn=gap,
           beam_turn=int(status[8]) if turn>=0 else '',unsafe_command=turn>=0 and bool(status[8] or gap>=3.50),
           prefix=sig,**y,**dict(zip(METRICS,status[10:23])))

def evaluate(job,policies=arms,variant='shelf',scene=Study):
    i,l,r,us,stress=job
    s=scene(i,l,variant,us)
    trial=Trial(s,i,l,r,us,stress)
    rows=[trial.inspect(c)for c in policies]
    if all(c in policies for c in (guard,reopen,rock)):
        assert len({r['prefix']for r in rows if r['arm']in ('original','guard','reopen','rock')})==1
    return rows

def batch(jobs,name,fun=evaluate,workers=6):
    t=time.time()
    with gzip.open(D/name,'xt')as stream,ThreadPoolExecutor(workers)as pool:
        for j,rows in enumerate(pool.map(fun,jobs)):
            if j==0:
                w=csv.DictWriter(stream,fieldnames=list(rows[0]))
                w.writeheader()
            w.writerows(rows)
            if j%10==0 or j+1==len(jobs):
                stream.flush()
                print(j+1,len(jobs),round(time.time()-t,1),flush=True)


from fingers_270101_1231 import Setback
from spacer_270101_1212 import rotation,baseline
from dataclasses import replace
three=replace(signal,name='raised',sides=True,wiggle=0)
one=replace(three,name='center',sides=False)
from package_270101_1236 import Combined
METRICS='peak_reaction_Nmm peak_drive_Nmm saturated_s max_speed_fraction min_reverse_fraction max_slow_s positive_work_mJ full_speed_lost_s pulses_rev end_speed_fraction net_rev max_error_fraction contact_work_mJ'.split()
soft=replace(three,name='soft',cap=1.5)
medium=replace(soft,name='medium',cap=4.)
hard=replace(soft,name='hard',cap=12.)
debounce=replace(medium,name='confirm',consecutive=3)
advance=replace(medium,name='advance',pulse=1)
withdraw=replace(medium,name='withdraw',pulse=2)
reverse=replace(medium,name='reverse',pulse=3)
confirm_rev=replace(reverse,name='confirmed_reverse',consecutive=3)
dev=[three,soft,medium,hard,debounce,advance,withdraw,reverse,confirm_rev]
group=[i for i in PANEL if active(i)]
loads=('solo','last2','pile','mixed')
def fixture(i,l,r,us,candidate=Combined):
    if l=='mixed':
        mix=np.random.default_rng(7753042+i*29+r).permutation([2074,12505,3661,12519])
        s=candidate.__new__(candidate)
        s.variant='shelf'
        Scene.__init__(s,baseline,[lib.cases[k] for k in [i,*mix]],lib,us*1e-6)
        return s
    return candidate(i,l,'shelf',us)

def test(job,policies=dev,offset=70000000,candidate=Combined):
    i,l,r,us,stress=job
    s=fixture(i,l,r,us,candidate)
    tr=Trial(s,*job,offset)
    out=[]
    for c in policies:
        row=tr.inspect(c)
        x,st,ev,log=tr.arrays
        if c.cap:assert log[11]<=c.cap+1e-6
        assert (ev[:,6]>0).sum()<=1
        if row['turn']>=0:assert not ev[row['turn']+1:,7].any()
        real_signal=np.flatnonzero(ev[:,0])
        report=dict(actual_first=int(real_signal[0])if len(real_signal)else -1,
                    phantom_trigger=row['seen']>=0 and not ev[:row['seen']+1,0].any(),
                    pocket_width=round(s.pocket[1]*2,3),
                    sensor_risk=math.hypot(tr.dx,tr.dz)>=.15,
                    cap=c.cap,reflected=c.inertia,rail_g=c.mass,policy=c.pulse,
                    location='none',hardware=candidate.__name__)
        if row['outcome']in ('no_signal','inhibit'):
            pos=x[-1,-s.n*7:].reshape(-1,7)
            last=pos[np.argmax(pos[:,1])]
            y,z=last[1:3]
            report['location']='neck' if z>43 else 'rear' if y<-54 else 'stairs' if y<-27 else 'ramp' if y<-12.675 else 'throat'
        out.append(dict(**row,**report))
    return out

def regress():
    from package_270101_1236 import Trial as Old, three as ctl
    for i,l,r in [(2074,'pile',0),(7962,'last2',2),(9013,'mixed',3),(238,'solo',0)]:
        s=fixture(i,l,r,62.5)
        args=(s,i,l,r,62.5,1)
        a,b=Old(*args),Trial(*args)
        oa,ob=a.inspect(ctl),b.inspect(three)
        assert all(oa[k]==ob[k]for k in oa)
        for t,u in zip(a.arrays[:3],b.arrays[:3]):assert np.array_equal(t,u)
    print('Trajectory, events, outcomes and contact data match the earlier controller on 4 starts.')
    s=fixture(2074,'solo',0,62.5)
    s.model.geom_contype[:]=0
    s.model.geom_conaffinity[:]=0
    tr=Trial(s,2074,'solo',0,62.5,0)
    tr.motion(medium)
    x,_,_,log=tr.arrays
    assert log[10]==0 and log[21]<1e-10
    assert np.max(abs(x[:,0]+x[:,2]))<1e-10 and np.max(abs(x[:,1]+x[:,3]))<1e-10
    print('Unloaded speed held and rails remained opposite.',log[10:23])
if __name__=='__main__':
    regress()
    batch([(i,l,r,62.5,1) for r in range(2) for i in group for l in loads],
          'development_270101_1246.csv.gz',test,6)


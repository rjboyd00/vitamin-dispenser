"""Paired, sensor-actuated drum control. Compare the same physics and the same initial configurations."""
from pathlib import Path
import sys,subprocess,ctypes as ct,math,gzip,csv,hashlib
from dataclasses import dataclass
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'throat_270101_1212'))
from check_270101_1217 import Study, Scene, mj, np, seed, decode, score, lib, PANEL, active, run, ThreadPoolExecutor, time
M=Path(mj.__file__).parent
source=D/'cam_270101_1229.cpp'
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
    def __init__(self,s,i,l,r,us,stress):
        self.s=s
        self.base=s.design
        self.key=seed(i,l,r)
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
        cfg=np.array([c!=legacy,c.trigger,c.early,c.preload,c.tries,c.wiggle,c.coast,self.delay,self.dx,self.dz,c.cutoff,c.sides],float)
        steps=round((2.66 if c==legacy else 3.42)/s.dt)
        stride=round(.01/s.dt)
        assert steps%stride==0
        x=np.empty((steps//stride+1,m.nq));st=np.zeros(10+2*s.n)
        ev=np.zeros((401,10));status=np.zeros(12)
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
           prefix=sig,**y)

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

if __name__=='__main__':
    if 'run' in sys.argv:
        batch([(i,l,r,62.5,1)for l in ('pile','last2')for i in [2074,9013]for r in range(4,24)],'recovery_270101_1229.csv.gz')
        batch([(i,l,r,62.5,1)for l in ('pile','last2','solo')for i in PANEL if active(i)for r in range(4)],'screen_270101_1229.csv.gz')
    else:
        for r in evaluate((2074,'pile',4,62.5,1)):
            print(*(r[k]for k in ('arm','seen','turn','attempt','gap_turn','outcome','max_overlap_mm','prefix')))

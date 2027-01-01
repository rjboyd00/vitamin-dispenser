"""Extend the exact same drive with a per-body lower-plane crossing log, unfiltered by X and Y."""
from drive_270101_1246 import *
import drive_270101_1246 as core
from pathlib import Path
from functools import partial
import tempfile
def extended():
    block='crossed[i]=1;'
    new=block+'''
                double* event=report+23+3*i;
                event[0]=t+m->opt.timestep;event[1]=p[0];event[2]=p[1];'''
    src=source.read_text()
    assert src.count(block)==1
    with tempfile.TemporaryDirectory() as tmp:
        libpath=Path(tmp)/'events_270101_1249.dylib'
        subprocess.run(['/usr/bin/clang++','-std=c++17','-O3','-dynamiclib','-x','c++','-I'+str(M/'include'),'-','-x','none',
                    str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(libpath)],input=src.replace(block,new),text=True,check=True)
        fun=ct.CDLL(str(libpath)).simulate
        fun.argtypes=dyn.argtypes;fun.restype=ct.c_int
    return fun
wide=extended()

class Log(Trial):
    def motion(self,c):
        s=self.s;m=s.model;d=s.data
        assert s.n<=12
        mj.mj_resetData(m,d)
        d.qpos[-s.n*7:]=self.start.reshape(-1)
        cfg=np.array([c!=legacy,c.trigger,c.early,c.preload,c.tries,c.wiggle,c.coast,self.delay,self.dx,self.dz,c.cutoff,c.sides,
                      c.cap,c.inertia,c.mass,c.consecutive,c.pulse,c.lag,c.fraction],float)
        steps=round(3.42/s.dt);stride=round(.01/s.dt)
        assert steps%stride==0
        x=np.empty((steps//stride+1,m.nq));st=np.zeros(10+2*s.n)
        ev=np.zeros((401,10));status=np.zeros(64)
        signals=[x,st,cfg,self.noise,ev,status]
        result=wide(m._address,d._address,s.n,steps,stride,*self.base.drive(),*[v.ctypes.data for v in signals])
        x=x[:int(st[-1])]
        assert result<0 or (len(x)==result and result==status[5]+1)
        assert np.array_equal(x[0,-s.n*7:],self.start.ravel())
        self.arrays=x,st,ev,status
        return result if result<0 else 0
    def inspect(self,c):
        r=super().inspect(c)
        s=self.s
        x,st,ev,status=self.arrays
        fall=status[23:23+3*s.n].reshape(-1,3)
        mask=fall[:,0]>0
        old=(mask & (abs(fall[:,1])<24)&(fall[:,2]>-15.2)&(fall[:,2]<20))
        assert np.array_equal(st[7+s.n:7+2*s.n],fall[:,0]*old)
        if not r['unresolved']:assert int(old.sum())==r['exits']
        n=int(mask.sum())
        early=bool(n and (r['turn']<0 or fall[mask,0].min()<=.01*r['turn']))
        first=fall[mask,0].min() if n else ''
        honest=n==1 and not early and not r['unresolved'] and r['one']
        strict=bool(honest and r['success'] and not r['unsafe_command'])
        clean=bool(honest and not any(r[k] for k in ('stall','escaped','overlap_flag','pinch_flag','unsafe_command')))
        ff=lambda j:'|'.join(str(round(q,6)) for q in fall[mask,j])
        return dict(**r,lower=n,extra=int((mask&~old).sum()),early=early,first_fall=first,
          lower_ids='|'.join(str(i)for i in np.flatnonzero(mask)),lower_s=ff(0),lower_x=ff(1),lower_y=ff(2),
          counted_one=honest,strict_broad=strict,no_warning_one=clean,
          floor=round(s.pocket[2],5),nominal_flat=flat(s), focal_lower=bool(mask[0]))

def flat(s):
    v=s.vs[0]
    x=np.abs(v[:,0]-(v[:,0].min()+v[:,0].max())/2)
    z=v[:,1]-v[:,1].min()+s.pocket[2]
    return bool(np.ptp(v[:,2])+.5<=s.pocket[0]+1e-8 and x.max()+.25<=s.pocket[1]+1e-8 and
        min(z-x)>=9.595+.25*math.sqrt(2) and (x*x+z*z).max()<=21.75**2)

class Crown(Combined):
    def track(self):
        # Reuse the exact shelf and rib constructor. Adjust only the desired floor height.
        v=self.vs[0]
        x=v[:,0]-(v[:,0].min()+v[:,0].max())/2
        z=v[:,1]-v[:,1].min()
        floor=math.floor(10*min(np.sqrt(21.45**2-x*x)-z))/10
        orig=self.cases[0]
        self.cases[0]=dict(orig,thickness_mm=math.sqrt(21.8**2-4.58**2)-.55-(floor if floor>14.4 else 12.95))
        try:super().track()
        finally:self.cases[0]=orig
        assert abs(self.pocket[2]-(floor if floor>14.4 else 12.95))<1.e-6
core.Trial=Log
def broad(job):
    a=test(job,[three,medium,debounce,confirm_rev],80000000)
    b=test(job,[debounce],80000000,Crown)
    return a+b
def historic(job):return test(job,[three],70000000)
def validate_reference():
    with gzip.open(D.parent/'interlock_270101_1227'/'package_270101_1236.csv.gz','rt')as h:
        ref={r['seed']:r for r in csv.DictReader(h)if r['hardware']=='Combined'and r['us']=='62.5' and r['stress']=='1' and int(r['rep'])<4}
    with gzip.open(next(D.glob('reaudit_*.csv.gz')),'rt')as h:
        new=list(csv.DictReader(h))
    assert len(new)==len(ref)==368
    for r in new:
        q=ref.pop(r['seed'])
        for key in q.keys()&r.keys():
            assert q[key]==r[key],(key,r['seed'],q[key],r[key])
    assert not ref
    print('All 368 attempts reproduced in every shared field.')
if __name__=='__main__':
    jobs=[(i,l,r,62.5,1)for r in range(4) for i in group for l in loads]
    assert len(jobs)==368
    if sys.argv[-1]=='prior':
        batch(jobs,'reaudit_270101_1249.csv.gz',historic,4)
        validate_reference()
    elif sys.argv[-1]=='new':
        batch(jobs,'confirm_270101_1249.csv.gz',broad,6)


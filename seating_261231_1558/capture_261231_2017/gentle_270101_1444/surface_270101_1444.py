"""Instrument the guarded feeder without changing its motion. C++17 interface includes two extra arrays."""
from pathlib import Path
import sys
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'roll_feed_270101_1328'))
from corner_270101_1440 import *
from functools import partial
def build():
    p=folder/'observer_270101_1444.cpp'
    code=(root/'park_270101_1337.cpp').read_text()
    for key,repl in [('extern "C" int simulate','#include "exposure_270101_1444.hpp"\nextern "C" int simulate'),
        ('double *events,double *report){','double *events,double *report,const int *zone,double *table){\n    Exposure observer(table,zone);'),
        ('mj_step(m,d);','mj_step(m,d);\n        observer.track(m,d,n,t);')]:
        assert code.count(key)==1
        code=code.replace(key,repl)
    if not p.exists():
        with p.open('x')as f:f.write(code)
    assert p.read_text()==code
    func=engine(p)
    assert p.with_suffix('.dylib').stat().st_mtime>=(folder/'exposure_270101_1444.hpp').stat().st_mtime
    func.argtypes=[*Shift.solver.argtypes,ct.c_void_p,ct.c_void_p]
    return func
observe=build()
zones='pair fixed hopper stair lip back jaw floor wall drum'.split()
fields='peak_N time_s geom pill x y z closing_mm_s compression_mJ slip_mJ impulse_Ns overlap_mm sum_N'.split()
opposed='peak_N time_s zone_a zone_b pill x y z longest_ms impulse_Ns'.split()
def assign(s):
    m=s.model
    assert m.npair==0 and int(m.opt.cone)==1 and (m.geom_condim==6).all() and s.n<=12
    body=lambda joint:int(m.joint(joint).bodyid[0])
    assert [body(k)for k in ['ly','ry','drum','gl','gr']]==[2,3,4,5,6]
    assert m.nbody-s.n==7 and m.ngeom>=156
    z=np.ones(m.ngeom,np.int32)
    z[m.geom_bodyid>=7]=0
    z[m.geom_bodyid==1]=2
    z[np.isin(m.geom_bodyid,[2,3])]=3
    assert list(m.geom_dataid[20:24])==[-1,2,3,4]
    z[20:24]=4
    z[np.isin(m.geom_dataid,[80,81])]=5
    z[np.isin(m.geom_bodyid,[5,6])]=6
    z[m.geom_bodyid==4]=9
    z[m.geom_dataid==83]=7
    z[(m.geom_bodyid==4)&np.isin(m.geom_dataid,[102,103,105,106,107,108])]=8
    assert (z==7).sum()==1 and (z==6).sum()==2 and (z==0).sum()==s.n
    assert (m.geom_priority[z>0]==1).all() and (m.geom_priority[z==0]==0).all()
    return z
@dataclass(frozen=True)
class Surface:
    name:str
    faces:tuple=()
    tau:float=.001
    ratio:float=.335
    mu:float=.23
    def set(self,m,z):
        ids=np.isin(z,[zones.index(k)for k in self.faces])
        assert not np.any(z[ids]==0)
        assert np.allclose(m.geom_solref[z>0],[.001,.335]) and np.allclose(m.geom_friction[z>0,0],.23)
        m.geom_solref[ids]=[self.tau,self.ratio]
        m.geom_friction[ids,0]=self.mu
        return ids
ref=Surface('base')
def pad(name,names,mu=.23,tau=.0016,ratio=.48):
    return Surface(name,tuple(names.split()),tau,ratio,mu)
def clearance(v,t):
    x=v[:,0]-(v[:,0].min()+v[:,0].max())*.5
    h=21.28-16.103460535539504
    a=(3.385-t)/h
    return min(3.385-max(abs(x)),*(np.min(t+a*(z-z.min())-abs(x))/np.hypot(1,a) for z in (v[:,1],-v[:,1])))
@lru_cache(None)
def corrected(i):
    v=lib.vertices(i).astype(float)
    for t in (2.25,2.7,3.,3.385):
        g=clearance(v,t)
        if g>=.16-1e-6:break
    profile=parked if t==3.385 else Width('fit',family=(t,))
    return profile,t,g
class Monitor(Shift):
    def __init__(self,*args,profile,face):
        super().__init__(*args,profile=profile)
        self.zone=assign(self.s)
        self.data=np.zeros((12,13),float)
        self.face=face
        self.ids=face.set(self.s.model,self.zone)
    def solver(self,*args):
        return observe(*args,self.zone.ctypes.data,self.data.ctypes.data)
    def trial(self):
        r=super().trial()
        assert np.isfinite(self.data).all()
        for i,k in enumerate(zones+['any']):
            for j,x in enumerate(fields):r[k+'_'+x]=float(self.data[i,j])
        for j,x in enumerate(opposed):
            val=self.data[-1,j]
            r['opp_'+x]=zones[int(val)]if x.startswith('zone_')else float(val)
        r['changed_geoms']=int(self.ids.sum())
        r['face']=self.face.name
        assert abs(r['opp_longest_ms']-float(r['opposing_ms']))<.11
        return r
def trials(job,cls,off,faces,profile=None,control=guarded):
    i=job[0]
    if profile is None:profile=corrected(i)[0]if cls==Narrow else original
    out=[]
    for face in faces:
        trial=partial(Monitor,face=face)
        r,=try_all(job,[profile],{i:cls},off,control,engine=trial)
        r.update(toe=corrected(i)[1] if cls==Narrow else '',gap=corrected(i)[2] if cls==Narrow else '')
        out.append(r)
    assert len({r['pose']for r in out})==1
    return out
def matched(job):
    i=job[0]
    p,off=(E,173000000)if i in E else (C,121000000)if i in C else (D4,146000000)
    return trials(job,p[i],off,[ref])
if __name__=='__main__':
    print(Counter(corrected(i)[1]for i in E|restricted(C)|restricted(D4)))
    jobs=plans(E,range(3))+plans(restricted(C),range(3))+plans(restricted(D4),range(3),31.25)
    np.random.default_rng(12458).shuffle(jobs)
    run_batch(jobs,folder/'resized_270101_1444.csv.gz',matched,5)

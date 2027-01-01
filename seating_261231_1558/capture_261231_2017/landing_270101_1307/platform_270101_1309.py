"""Try alternate jaw profiles, motion timing, and an upper beam. All previous outlet checks stay active."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'clutch_270101_1243'))
from holdout_270101_1300 import *
from dataclasses import dataclass
from functools import lru_cache,partial
from spacer_270101_1212 import box
from summarize_270101_1257 import totals,by,paired
from concurrent.futures import ThreadPoolExecutor
import time
def engine(source):
    dst=source.with_suffix('.dylib')
    if not dst.exists():
        subprocess.run(['clang++','-std=c++17','-O3','-dynamiclib','-I'+str(M/'include'),str(source),
             str(M/'libmujoco.4.2.0.dylib'),'-Wl,-rpath,'+str(M),'-o',str(dst)],check=True)
    assert dst.stat().st_mtime>=source.stat().st_mtime
    func=ct.CDLL(str(dst)).simulate
    func.argtypes=dyn.argtypes;func.restype=ct.c_int
    return func
solve=engine(here/'platform_270101_1308.cpp')
@dataclass(frozen=True)
class Design:
    name:str
    jaw:str='stock'
    mode:int=1
    rest:int=12
    opening:int=9
    dwell:int=12
    beam:float=-10.
    roof:float=0.
    height:float=25.9
    brake:float=.070
    def control(self):
        return replace(debounce,name=self.name,coast=self.brake)
base=Design('reference',mode=0)
start=Design('parked_open',mode=4)
above=Design('upper_trigger',mode=2)
deck=Design('split')
flatdeck=Design('flat','flat')
bevel=Design('bevel','bevel')
roof=replace(flatdeck,name='low_ceiling',roof=.95)
late=replace(flatdeck,name='further_in',beam=-6.75)
quick=replace(flatdeck,name='fast_drop',opening=4,rest=8,dwell=15)
passed=replace(flatdeck,name='passage',mode=3)
tests=[base,start,above,deck,flatdeck,bevel,roof,late,quick,passed]
class Landing:
    setting=None
    def track(self):
        super().track()
        opt=self.setting
        if opt.jaw!='stock':
            for j,side in enumerate((-1,1)):
                tag=['gl','gr'][j]
                idx,=[i for i,g in enumerate(self.mechanism)if f'name="{tag}"'in g]
                line=self.mechanism[idx]
                assert line.count('<geom ')==1
                pts=[(36,22.85),(5.05,22.85)]
                if opt.jaw=='flat':pts+=[(5.05,24.),(36,24.)]
                elif opt.jaw=='bevel':pts+=[(5.05,23.45),(5.75,24.20),(36,24.20)]
                else:raise ValueError(opt.jaw)
                jaw=self.hull([[side*x,y,z]for x,z in pts for y in (-12.,12.)])
                self.mechanism[idx]=line.split('<geom ')[0]+jaw+'</body>'
                # Fill the excess guide height on the housing after thinning the sliding forks.
                self.static.append(box((side*(4.875+31)/2,0,24.775),((31-4.875)/2,12.675,.325)))
        if opt.roof:
            z=24.+lib.cases[self.target]['thickness_mm']+opt.roof
            self.static.append(box((0.,(self.face-12.35)/2,z+1.),(4.5,(self.face+12.35)/2,1.)))
@lru_cache(maxsize=None)
def rig(cls,opt):return type(cls.__name__+opt.name,(Landing,cls),dict(setting=opt))

class Session(Inspect):
    solver=staticmethod(solve)
    def __init__(self,s,i,l,r,us,stress,offset,opt):
        super().__init__(s,i,l,r,us,stress,offset)
        self.opt=opt
        rng=np.random.default_rng(self.key+13901300)
        self.dy,self.uz=rng.normal(0,[.08,.06])*stress
        noise=np.zeros(2560);noise[:self.noise.size]=self.noise.ravel()
        for t in np.flatnonzero(rng.random(511)<.001*stress):
            noise[2048+t:2050+t]=rng.choice([-1.,1.])
        self.errors=noise
    def settings(self,c):
        o=self.opt
        return [1,c.trigger,c.early,c.preload,c.tries,c.wiggle,c.coast,self.delay,self.dx,self.dz,c.cutoff,c.sides,
             c.cap,c.inertia,c.mass,c.consecutive,c.pulse,c.lag,c.fraction,o.mode,o.rest,o.opening,o.dwell,o.beam,o.height,self.dy,self.uz]
    def motion(self,c):
        s=self.s;m=s.model;d=s.data
        mj.mj_resetData(m,d)
        d.qpos[-s.n*7:]=self.start.reshape(-1)
        cfg=np.array(self.settings(c),float)
        steps=round(4.60/s.dt);stride=round(.01/s.dt)
        assert steps%stride==0 and s.n<=12
        x=np.empty((steps//stride+1,m.nq));st=np.zeros(10+2*s.n)
        ev=np.zeros((512,10));status=np.zeros(1120)
        signals=[x,st,cfg,self.errors,ev,status]
        result=self.solver(m._address,d._address,s.n,steps,stride,*self.base.drive(),*[v.ctypes.data for v in signals])
        x=x[:int(st[-1])]
        assert result<0 or (len(x)==result and result==status[5]+1)
        assert np.array_equal(x[0,-s.n*7:],self.start.ravel())
        self.arrays=x,st,ev,status
        return result if result<0 else 0
    def trial(self):
        s=self.s;o=self.opt
        r=self.inspect(o.control())
        x,st,ev,status=self.arrays
        assert (ev[:,6]>0).sum()<=1
        assert status[11]<=4.000001
        if r['turn']>=0:assert not ev[r['turn']+1:,7].any()
        top=status[608:1120];raw=np.flatnonzero(top)
        sel=int(status[61]);cross=np.flatnonzero(ev[:,0])
        high=o.mode in (1,2,3)
        phantom=r['seen']>=0 and not (top if high else ev[:,0])[:r['seen']+1].any()
        assert r['turn']<0 or not high or (sel>0 and r['turn']>=sel+o.opening+o.dwell+18)
        if high and r['turn']>=0 and o.mode==3:assert status[63]>=sel
        anti=bool(r['turn']>=0 and not len(cross))
        return dict(**r,insert=s.target,triggered_empty=phantom,no_cross_turn=anti,
            drop=sel,high_first=int(raw[0])if len(raw)else -1,lower_first=int(cross[0])if len(cross)else -1,lower_confirm=int(status[63]),
            beam_y=o.beam,dy=self.dy,uz=self.uz,
            clipping=bool(math.hypot(self.dx,self.dz)>=.15 or (high and math.hypot(self.dy,self.uz)>=.15)))
def run_one(job,opt,models=assignment,offset=90000000):
    i,l,r,us,stress=job
    s=fixture(i,l,r,us,rig(models[i],opt))
    return Session(s,*job,offset,opt).trial()
def run_job(job,opts=tests,models=assignment,offset=90000000):
    rows=[run_one(job,o,models,offset)for o in opts]
    assert len({row['pose']for row in rows})==1
    return rows
def run_batch(jobs,filename,work,workers=6):
    t=time.time()
    with gzip.open(here/filename,'xt')as stream,ThreadPoolExecutor(workers)as pool:
        for j,rows in enumerate(pool.map(work,jobs)):
            if j==0:
                w=csv.DictWriter(stream,fieldnames=list(rows[0]))
                w.writeheader()
            w.writerows(rows)
            if j%10==0 or j+1==len(jobs):
                stream.flush()
                print(j+1,len(jobs),round(time.time()-t,1),flush=True)
def plans(panel,rep,us=62.5,stress=1,ls=loads[:3]):
    return [(i,l,r,us,stress)for r in rep for i in panel for l in ls]
if __name__=='__main__':
    run_batch(plans(assignment,[0]),'platform_270101_1309.csv.gz',run_job,6)


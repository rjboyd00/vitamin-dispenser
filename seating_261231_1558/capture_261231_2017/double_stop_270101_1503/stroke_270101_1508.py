"""Change only the travel command to the existing driven spring, with an optional shallower retry.
No simulated pillar position or contact force is used as a trigger.
"""
from walls_270101_1507 import *
def compile_jaws():
    p=OUT_J/'stroke_270101_1508.cpp'
    code=(folder/'observer_270101_1444.cpp').read_text()
    key='            double f=.5*(1-cos(PI*frac)),v=.5*PI*rate*sin(PI*frac);'
    assert code.count(key)==1
    code=code.replace(key,key+"""
            if(live && turn<0 && seen>=0 && attempt==0 && cfg[40]>0) {
                // Same sense, recheck, and turn times, changed closure target only.
                f=step01((t-.01*seen-cfg[41])/cfg[40]);
            }
            const double qopen=(attempt>0 && turn<0)?cfg[43]:cfg[42];
            if(k==0 && qopen>0)for(int id:{10,11})setPosition(id,qopen,0.);
            if(qopen>0)f=(qopen+(3.4-qopen)*f)/3.4;
            """)
    if not p.exists():
        with p.open('x')as f:f.write(code)
    assert p.read_text()==code
    func=engine(p)
    func.argtypes=observe.argtypes
    return func
stroke=compile_jaws()
@dataclass(frozen=True)
class Jaw(Shape17):
    closure:float=0.
    lag:float=0.
    opening:float=0.
    backoff:float=0.
class Motion(Check):
    def settings(self,c):
        cfg=super().settings(c)
        assert len(cfg)==40 and c.tries==2
        p=self.profile
        return cfg+[p.closure,p.lag,p.opening,p.backoff]
    def solver(self,*args):return stroke(*args,self.zone.ctypes.data,self.data.ctypes.data)
    def trial(self):
        r=super().trial()
        s=self.s; m=s.model;q=self.arrays[0]
        pos=q[:,m.joint('gl').qposadr[0]]
        assert max(pos)<3.401 and min(pos)>-.001
        return dict(**r,minimum_stroke_mm=float(min(pos)),peak_stroke_mm=float(max(pos)))
full=Jaw('same')
tiny=Jaw('partial',backoff=2.40)
now=Jaw('early',closure=.12)
brief=Jaw('early75',closure=.075)
slim=Jaw('slim',opening=1.3,backoff=1.3)
thin=Jaw('thin',opening=1.75,backoff=1.75)
control_set=[full,tiny,now,brief,slim,thin,replace(slim,name='slim75',closure=.075),
    replace(thin,name='thin75',closure=.075),Jaw('hold',closure=.09,backoff=2.4),
    Jaw('pause',closure=.10,lag=.08),Jaw('sweep75',closure=.075,parked=0)]
def run_motion(job):
    return compare(job,control_set,413000000,impl=Motion)
if __name__=='__main__':
    jobs=plans(BOTH,range(10))
    np.random.default_rng(3578).shuffle(jobs)
    run_batch(jobs,OUT_J/'stroke_270101_1508.csv.gz',run_motion,4)

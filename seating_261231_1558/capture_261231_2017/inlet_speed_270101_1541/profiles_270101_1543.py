"""Apply a slower initial stair velocity until 120 ms and ramp to 18 Hz over 120 ms."""
import shutil
from sweep_270101_1541 import *
from fish_270101_1449 import folder,engine,inlet
def build():
    src=folder/'inlet_270101_1449.cpp'
    local=OUT/'start_270101_1543.cpp'
    inc=OUT/'exposure_270101_1444.hpp'
    if not inc.exists():shutil.copyfile(folder/inc.name,inc)
    assert inc.read_bytes()==(folder/inc.name).read_bytes()
    code=src.read_text()
    a='double theta=0,omega=nominal,slow=0;'
    b='const double command=w;'
    assert code.count(a)==code.count(b)==1
    code=code.replace(a,'double theta=0,omega=nominal*cfg[40],slow=0;')
    code=code.replace(b,'const double command=w*(cfg[40]+(1.-cfg[40])*step01((t-.120)/.120));')
    if not local.exists():
        with local.open('x')as f:f.write(code)
    assert local.read_text()==code
    fn=engine(local)
    fn.argtypes=inlet.argtypes
    return fn
staged=build()
class Profile(SpeedTrace):
    def __init__(self,*args,initial,**kwargs):
        super().__init__(*args,**kwargs)
        self.initial=initial
    def settings(self,c):
        cfg=super().settings(c)
        assert len(cfg)==40 and self.opt.hz==18 and cfg[12]>0
        return cfg+[self.initial/18.]
    def solver(self,*args):
        self.trace=np.zeros(13*13)
        self.trace[-13:-10]=[-27.15-max(self.s.radii),-1000,1000]
        code=staged(*args,self.zone.ctypes.data,self.trace.ctypes.data)
        self.data[:]=self.trace[:-13].reshape(12,13)
        status=np.ctypeslib.as_array((ctypes.c_double*1120).from_address(args[-1]))
        self.torque,self.saturated,self.lost,self.rev=status[[11,12,17,20]]
        return code
def experiment(job,saved):
    out=[]
    for initial in (12.,0.):
        for surface in (ref,pads[2]):
            ctor=partial(Profile,face=surface,profile=original,initial=initial)
            q=make_trial(job,guarded,{job[0]:Long},516000000,ctor)
            r=q.trial()
            assert r['pose']==saved[key(r)]['pose']
            out.append(dict(**r,start_hz=initial))
    return out
def validate(job):
    a=simulate(job,{},516000000,[18.])
    for row,surface in zip(a,(ref,pads[2])):
        ctor=partial(Profile,profile=original,face=surface,initial=18.)
        b=make_trial(job,guarded,{job[0]:Long},516000000,ctor).trial()
        assert row==b,(job,[k for k in row if row[k]!=b[k]])
if __name__=='__main__':
    mode=sys.argv[1]
    us,name={'ramp':(31.25,'long'),'check':(15.625,'large')}[mode]
    jobs=plans(fish,range(15),us)
    np.random.default_rng(1543).shuffle(jobs)
    for k in plans(fish,[0],us):validate(k)
    print('18-Hz equivalence, 18 matched controls passed',flush=True)
    run_batch(jobs,OUT/(mode+'_270101_1543.csv.gz'),partial(experiment,saved=reference(name)),4)

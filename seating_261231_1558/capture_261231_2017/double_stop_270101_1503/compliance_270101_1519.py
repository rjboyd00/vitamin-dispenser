"""Give the walking rails finite moving mass and a compliant connection to the cam."""
from contact_270101_1517 import *
from coupling_270101_1447 import Flexible,spring_observe
def build_link():
    src=(folder/'coupled_270101_1447.cpp').read_text()
    stop=(folder/'inlet_270101_1449.cpp').read_text()
    step='        mj_step(m,d);'
    assert src.count(step)==stop.count(step)==1
    patch=stop[stop.index('        // Stop at a bounding'):stop.index(step)]
    code=src.replace(step,patch+step)
    p=OUT_J/'limited_270101_1519.cpp'
    if not p.exists():
        with p.open('x')as f:f.write(code)
    assert code==p.read_text()
    fn=engine(p)
    fn.argtypes=spring_observe.argtypes
    return fn
link=build_link()
class MovingFish(Fish,Flexible):
    def solver(self,*args):
        self.trace=np.zeros(13*13)
        self.trace[-13:-10]=[-27.15-max(self.s.radii),-1000,1000]
        code=link(*args,*[v.ctypes.data for v in (self.zone,self.trace,self.spring,self.flex)])
        self.data[:]=self.trace[:-13].reshape(12,13)
        return code
    def trial(self):
        return dict(**Fish.trial(self),K_N_mm=self.spring[0],B_Ns_mm=self.spring[1],rail_g=self.mass,
            **dict(zip('error_y_mm error_z_mm link_peak_N link_loss_mJ tracking_mm'.split(),self.flex)))
def sprung(job):
    out=[]
    for surface in (ref,pads[2]):
        q=make_trial(job,guarded,{job[0]:Long},516000000,
                     partial(MovingFish,profile=original,face=surface,stiffness=6.))
        out.append(dict(**q.trial(),opening=12.,arm=surface.name+'_spring'))
    return out
def extreme(job):
    a=long_test(job)
    b=sprung(job)
    for r in a:
        for k in b[0].keys()-r.keys():r[k]=''
    assert len({r['pose']for r in a+b})==1
    return a+b
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='spring':
        jobs=plans(fish,range(15),31.25)
        func=sprung
    elif mode=='repeat':
        with gzip.open(OUT_J/'long_270101_1517.csv.gz','rt')as f:
            hot={key(t)for t in csv.DictReader(f) if float(t['any_peak_N'])>=5 or float(t['opp_longest_ms'])>=10}
        assert len(hot)==11
        jobs=[(*k,us,1)for k in sorted(hot)for us in (15.625,7.8125)]
        func=extreme
    else:raise ValueError(mode)
    np.random.default_rng(151931).shuffle(jobs)
    run_batch(jobs,OUT_J/f'{mode}_270101_1519.csv.gz',func,4)

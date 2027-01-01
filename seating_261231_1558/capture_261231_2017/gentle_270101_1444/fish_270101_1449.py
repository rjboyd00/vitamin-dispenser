"""25 mm test bodies. Stop at conservative approach to receiving hardware. Never score a dispense."""
from coupling_270101_1447 import *
def build_inlet():
    p=folder/'inlet_270101_1449.cpp'
    code=(folder/'observer_270101_1444.cpp').read_text()
    key='        mj_step(m,d);'
    repl="""        // Stop at a bounding sphere reaching Y -27.15 or at time limit.
        double *trace=table+12*13;
        for(int i=0;i<n;i++){
            auto pos=d->qpos+nq-7*(n-i);
            trace[1]=max(trace[1],pos[1]);
            trace[2]=min(trace[2],pos[2]);
        }
        trace[3]=t;
        if(trace[1]>=trace[0] || t>=1.35)break;
        mj_step(m,d);"""
    assert code.count(key)==1
    code=code.replace(key,repl)
    if not p.exists():
        with p.open('x')as f:f.write(code)
    assert p.read_text()==code
    func=engine(p)
    func.argtypes=observe.argtypes
    return func
inlet=build_inlet()
class Wide(Long):
    # Same inner-wall trim as the independent 15.2 mm wing test.
    def hopper(self):
        super().hopper()
        for j in (0,1):
            el=ET.fromstring(self.assets[j])
            v=np.fromstring(el.attrib['vertex'],sep=' ').reshape(-1,3)
            x=abs(v[:,0]);inner=x<6.01
            assert inner.sum()==4 and np.allclose(x[inner],6)
            edge=min(x[~inner]);assert edge>7.6
            f=1.6/(edge-6.)
            v[inner,0]=np.sign(v[inner,0])*7.6
            y=abs(v[np.argmin(abs(x-edge)),1])
            v[inner,1]=np.sign(v[inner,1])*((1-f)*abs(v[inner,1])+f*y)
            v[inner&(v[:,2]>0),2]+=1.6*.67
            el.set('vertex',' '.join(map(str,v.ravel())))
            self.assets[j]=ET.tostring(el,encoding='unicode')
class Fish(Monitor):
    def solver(self,*args):
        self.trace=np.zeros(13*13)
        self.trace[-13:-10]=[-27.15-max(self.s.radii),-1000,1000]
        code=inlet(*args,self.zone.ctypes.data,self.trace.ctypes.data)
        self.data[:]=self.trace[:-13].reshape(12,13)
        return code
    def trial(self):
        # No dose decoding, since the request ends before the receiving ramp.
        s=self.s;m=s.model;d=s.data
        mj.mj_resetData(m,d);d.qpos[-s.n*7:]=self.start.reshape(-1)
        cfg=np.array(self.settings(self.opt.control()),float)
        stride=round(.01/s.dt)
        x=np.zeros((201,m.nq));st=np.zeros(10+2*s.n)
        ev=np.zeros((512,10));status=np.zeros(1120)
        result=self.solver(m._address,d._address,s.n,200*stride,stride,*self.base.drive(),
                            *[v.ctypes.data for v in (x,st,cfg,self.errors,ev,status)])
        limit,front,low,stop=self.trace[-13:-9]
        assert np.isfinite(self.data).all()
        assert np.array_equal(self.start.ravel(),x[0,-7*s.n:])
        assert not self.data[4:10,0].any(),self.data[4:10,0]
        r=dict(**self.meta,face=self.face.name,status=min(result,0),limit=limit,front=front,low=low,stop=stop,
            reached=bool(result>0 and front>=limit),initial_overlap=st[5],max_depth=st[0],max_mm_s=st[6])
        for i,k in enumerate(zones[:4]+['any']):
            for j,x in enumerate(fields):r[k+'_'+x]=float(self.data[10 if k=='any'else i,j])
        for j,x in enumerate(opposed):
            val=self.data[-1,j]
            r['opp_'+x]=zones[int(val)]if x.startswith('zone_')else float(val)
        return r
def compare_fish(job):
    out=[]
    for cls,opening in [(Long,12.),(Wide,15.2)]:
        for face in (ref,damped,pad('grip',up,.60)):
            q=make_trial(job,guarded,{job[0]:cls},284000000,partial(Fish,profile=original,face=face))
            out.append(dict(**q.trial(),opening=opening))
    assert len({r['pose']for r in out})==1
    return out
fish=[61,3661,121]
if __name__=='__main__':
    jobs=plans(fish,range(4))+plans(fish,range(4),31.25)
    np.random.default_rng(449181).shuffle(jobs)
    run_batch(jobs,folder/'fish_270101_1449.csv.gz',compare_fish,3)

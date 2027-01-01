"""Apply the same mild contact model to only three teeth on each side of the landing zone."""
from contact_270101_1517 import *
@dataclass(frozen=True)
class Six(Surface):
    wings:bool=False
    def set(self,m,z):
        teeth=np.isin(m.geom_dataid,[50,51,52,59,60,61])&(z==3)
        assert np.array_equal(np.flatnonzero(teeth),[117,118,119,128,129,130])
        assert np.array_equal(m.geom_bodyid[teeth],[2,2,2,3,3,3])
        assert np.allclose(m.geom_pos[teeth,1],[-61.7,-56,-50.3,-63.1,-57.4,-51.7],atol=.1)
        updated=z.copy()
        updated[(z==3)&~teeth]=1
        s=pads[2]if self.wings else pads[0]
        ids=s.set(m,updated)
        assert np.array_equal(ids,teeth|((z==2)&self.wings))
        assert (m.geom_friction[z>0,0]==.23).all()
        return ids
test=[Six('six'),Six('six_wings',wings=True)]
def local(job):
    out=[]
    for f in test:
        p=replace(immediate,name=f.name)
        row,=compare(job,[p],438000000,face=f,impl=Motion)
        out.append(row)
    return out
def approach(job):
    out=[]
    for f in test:
        q=make_trial(job,guarded,{job[0]:Long},516000000,partial(Fish,profile=original,face=f))
        out.append(dict(**q.trial(),opening=12.,arm=f.name))
    return out
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='local':
        jobs=plans(group17,range(3))
        fn,workers=local,8
    elif mode=='localfine':
        jobs=plans(group17,[0],31.25)
        fn,workers=local,5
    elif mode=='localoil':
        jobs=plans(fish,range(15),31.25)+plans(fish,range(15),15.625)
        fn,workers=approach,4
    else:raise ValueError(mode)
    np.random.default_rng(152614).shuffle(jobs)
    run_batch(jobs,OUT_J/f'{mode}_270101_1526.csv.gz',fn,workers)

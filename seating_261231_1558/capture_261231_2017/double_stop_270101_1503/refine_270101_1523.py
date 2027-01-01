"""Preselected matched repeats for the smooth and high-friction material comparisons."""
from compliance_270101_1519 import *
def thin(job):
    out=[]
    for surface in [ref,pads[0],pads[2],pads[3]]:
        p=immediate if surface==ref else replace(immediate,name=surface.name)
        r,=compare(job,[p],438000000,face=surface,impl=Motion)
        out.append(r)
    assert len({r['pose']for r in out})==1
    return out
def large(job):
    out=[]
    for surface in (ref,pads[2]):
        q=make_trial(job,guarded,{job[0]:Long},516000000,partial(Fish,profile=original,face=surface))
        out.append(dict(**q.trial(),opening=12.,arm=surface.name))
    rails=sprung(job)
    for r in out:
        for k in rails[0].keys()-r.keys():r[k]=''
    assert len({r['pose']for r in out+rails})==1
    return out+rails
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='thin':
        jobs=plans(group17,[0],31.25)
        func,workers=thin,8
    elif mode=='large':
        jobs=plans(fish,range(15),15.625)
        func,workers=large,4
    else:raise ValueError(mode)
    np.random.default_rng(152310).shuffle(jobs)
    run_batch(jobs,OUT_J/f'{mode}_270101_1523.csv.gz',func,workers)

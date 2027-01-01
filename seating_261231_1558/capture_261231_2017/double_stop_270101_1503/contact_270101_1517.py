"""Localize the effect of compliance while holding the pocket and timing fixed."""
from loading_270101_1512 import *
from fish_270101_1449 import Fish, fish, make_trial, Long, original
def mildly(name, location, sliding=.23):
    return pad(name, location, sliding, .00125, .395)
pads=[mildly('stair', 'stair'), mildly('wing', 'hopper'), mildly('both', 'stair hopper'),
      mildly('friction', 'stair', .60)]
def face_test(job):
    out=[]
    for surface in pads:
        p=replace(immediate, name=surface.name)
        r,=compare(job, [p],438000000,face=surface,impl=Motion)
        assert r['changed_geoms']>0
        out.append(r)
    assert len({r['pose']for r in out})==1
    return out
def long_test(job):
    out=[]
    for surface in [ref]+pads:
        q=make_trial(job,guarded,{job[0]:Long},516000000,partial(Fish,profile=original,face=surface))
        out.append(dict(**q.trial(),opening=12.,arm=surface.name))
    assert len({r['pose']for r in out})==1
    return out
if __name__=='__main__':
    name=sys.argv[1]
    if name=='faces':
        jobs=plans(group17,range(3))
        fn,workers=face_test,7
    elif name=='long':
        jobs=plans(fish,range(15),31.25)
        fn,workers=long_test,4
    else:raise ValueError(name)
    np.random.default_rng(1503774).shuffle(jobs)
    run_batch(jobs,OUT_J/f'{name}_270101_1517.csv.gz',fn,workers)

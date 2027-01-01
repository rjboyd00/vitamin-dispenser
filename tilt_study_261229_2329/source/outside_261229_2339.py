"""Secondary panel with reported whole masses. Keep the same eight drums."""
from testset_261229_2334 import *

def external():
    ps=[p for k,p in panel().items() if k.startswith('jp') or k.startswith('B')]
    assert len(ps)==75
    dims=np.array([[p[k] for k in ('length','diameter','thickness')] for p in ps])
    chosen=assigned(dims)
    _,dist=fit(dims,KIT)
    return [(p,str(k) or KIT[j],bool(k)) for p,k,j in zip(ps,chosen,dist.argmin(axis=1))]

if __name__=='__main__':
    jobs=[]
    for p,k,eligible in external():
        c=config(p,k,DRUMS[k],0,'direct',eligible=eligible)
        jobs.append(([c],range(4301,4304),1))
    run('outside',jobs,5)

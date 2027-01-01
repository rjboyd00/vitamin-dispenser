"""Fresh profiles on two selected upright slots, including all shared eligibility."""
from testset_261229_2334 import *
def signature(p):
    return tuple(p[x] for x in ('shape','length','diameter','thickness'))
def series():
    keys=['U028','U051']
    rows=registry()[1]
    ids=pick(geometry(rows),keys)
    assert (ids!='').sum()==5261
    rng=np.random.default_rng(4191)
    forbidden={signature(p) for p in panel().values()}
    forbidden.update(signature(p) for g in stratified().values() for p in g)
    groups=[]
    for k in keys:
        count=0
        for j in rng.permutation(np.flatnonzero(ids==k)):
            p=convert(rows[j])
            sig=signature(p)
            if sig in forbidden:continue
            forbidden.add(sig)
            c=config(p,k,DRUMS[k],0,'direct')
            groups.append(([c,dict(c,name=f'{k}.fine.0',step=.000125)],[5011],2))
            count+=1
            if count==24:break
        assert count==24
    return groups
if __name__=='__main__':
    run('shortlist',series(),6)

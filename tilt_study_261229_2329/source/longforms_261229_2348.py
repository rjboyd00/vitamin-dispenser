"""Form-specific check for softgels and hard capsules. Match the chute comparisons."""
from shortlist_261229_2345 import *
def selected():
    rows=registry()[1]
    dims=geometry(rows)
    a,_=fit(dims,list(DRUMS))
    rng=np.random.default_rng(5194)
    seen={signature(p) for p in panel().values()}
    seen.update(signature(p) for g in stratified().values() for p in g)
    seen.update(signature(configs[0]) for configs,_,_ in series())
    for form in ['softgel','hard_capsule']:
        rank=(a[np.array([r['form']==form for r in rows])]).sum(axis=0)
        idx=int(rank.argmax())
        k=list(DRUMS)[idx]
        print(form,k,rank[idx],flush=True)
        count=0
        for i in rng.permutation(np.flatnonzero(a[:,idx])):
            r=rows[i]
            if r['form']!=form:continue
            p=convert(r)
            if signature(p) in seen:continue
            seen.add(signature(p))
            yield (p,k)
            count+=1
            if count==12:break
        assert count==12
if __name__=='__main__':
    jobs=[]
    for p,k in selected():
        opts=[config(p,k,DRUMS[k],0,chute) for chute in ['shelf','direct']]
        jobs.append((opts,[5301,5302],2))
    # Same nominal oil shape and random seeds as the larger stock check with GEL.
    jobs.append(([config(CASES['oil'],'A222',DRUMS['A222'],0,f,30) for f in ['shelf','direct']],range(4511,4519),2))
    run('longforms',jobs,11)

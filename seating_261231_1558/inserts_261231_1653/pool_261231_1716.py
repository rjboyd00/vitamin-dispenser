"""Cross-check shortlisted boxes on new subsets and optimize fixed and sliding designs separately."""
from axial_261231_1701 import *
from local_261231_1709 import localjob
def one(job):
    i,js,b=job
    if b.shape[1]==2:b=constant(i,b)
    good=check(e[i],b,4000,23)>0
    if not good.all():good[~good]=hullcheck(i,b[~good],5200,24)>0
    return i,js[good]
def run(sliding,workers):
    sources=['slide_22','axial_25','adjustable_22','oneaxis_21'] if sliding else ['fixed_65','fixed_66','fixed_68','finer_83','first_89','allfixed_54']
    packs=[np.load(sorted(ROOT.glob(key+'_261231_*.npz'))[0])for key in sources]
    rows,b=combine([csr_matrix(p['hits']) for p in packs],[p['b']for p in packs])
    hits=rows.toarray().T.astype(bool)
    span=d[:,int(sliding):]
    valid=((b[None]>=span[:,None]+.5)&(b[None]<2*span[:,None])).all(2)
    ratio=b.prod(1)[None]/span.prod(1)[:,None]
    if sliding:ratio*=axial[:,None]/d[:,0,None]
    valid&=~hits & (ratio<3.20)
    print('dimensions',hits.shape,'additional pairs',valid.sum(),flush=True)
    jobs=[]
    for i in np.argsort(valid.sum(1)):
        ids=np.flatnonzero(valid[i])
        if len(ids):
            ids=ids[np.argsort(ratio[i,ids])][:13]
            jobs.append((i,ids,b[ids]))
    start=time.time()
    with mp.get_context('spawn').Pool(workers) as pool:
        for z,(i,js) in enumerate(pool.imap_unordered(one,jobs,chunksize=6)):
            hits[i,js]=True
            if (z+1)%1000==0:print(z+1,'of',len(jobs),'elapsed',round(time.time()-start,1),flush=True)
    tag='stopset' if sliding else 'staticset'
    store(csr_matrix(hits.T.astype('B')),b,tag)
    localjob(sorted(ROOT.glob(tag+'_261231_*.npz'))[-1],tag+'best',90000)
if __name__=='__main__':run(sys.argv[1]=='slide',int(sys.argv[2]))

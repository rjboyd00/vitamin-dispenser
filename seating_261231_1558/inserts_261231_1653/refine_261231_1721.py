"""Price additional pocket candidates on the difficult rows, then verify their coverage."""
from pool_261231_1716 import *
from enhance_261231_1702 import lp,corners

def screen(shapes,b,mask=None):
    dim=b.shape[1]
    dims=d[shapes,-dim:]
    tests=((b[None,:,:]>=dims[:,None,:]+.50)&(b[None,:,:]<2*dims[:,None,:])).all(axis=2)
    ratio=b.prod(1)[None,:]/dims.prod(1)[:,None]
    if dim==2:ratio*=axial[shapes,None]/d[shapes,0,None]
    tests&=ratio<3.25
    if mask is not None:tests&=mask
    return tests

def validate(pool,ids,boxes,tests):
    x=np.zeros(tests.shape,'B')
    back={i:j for j,i in enumerate(ids)}
    jobs=[(i,js,boxes[js]) for i,row in zip(ids,tests) if len(js:=np.flatnonzero(row))]
    for i,js in pool.imap_unordered(one,jobs,chunksize=8):
        x[back[i],js]=1
    return x

def enrich(pool,x,b,cycle,limit):
    base,h,y,_=lp(x,b)
    if b.shape[1]==3:
        pts=corners(h,np.random.default_rng(25+cycle))
    else:
        w=np.ceil((d[h,1:]+.50-1.e-6)*20)*.05+.00001
        pts=np.maximum(w[:,None],w[None,:]).reshape(-1,2)
    prev={tuple(row.round(6)) for row in b}
    z=np.unique(pts.round(6),axis=0)
    z=z[[tuple(row)not in prev for row in z]]
    if not len(z):return x,b
    tests=screen(h,z)
    chosen=(y@tests>1.0001)
    z=z[chosen];tests=tests[:,chosen]
    print('potential',len(z),'pairs',tests.sum(),flush=True)
    if not len(z):return x,b
    checks=validate(pool,h,z,tests)
    scores=y@checks
    valid=np.flatnonzero(scores>1.0001)
    seen=set();keep=[]
    for j in valid[np.argsort(-scores[valid],kind='stable')]:
        key=checks[:,j].tobytes()
        if key in seen:continue
        seen.add(key);keep.append(j)
        if len(keep)>=limit:break
    if not keep:return x,b
    more=z[keep]
    ids=np.arange(len(d))
    tests=screen(ids,more)
    tests[h]=False
    print('generate',len(more),'max price',scores.max(),'pairs',tests.sum(),flush=True)
    supplemental=validate(pool,ids,more,tests)
    supplemental[h]=checks[:,keep]
    return combine([x,csr_matrix(supplemental.T)],[b,more])

def runsearch(stem,tag,count,limit,nproc):
    start=time.time()
    x,b=read(ROOT/(stem+'.npz'))
    with mp.get_context('spawn').Pool(nproc)as pool:
        for cycle in range(count):
            before=len(b)
            x,b=enrich(pool,x,b,cycle,limit)
            if before==len(b):break
            print('cycle',cycle,len(b),'elapsed',round(time.time()-start,1),flush=True)
            t=tag+str(cycle)
            store(x,b,t)
            localjob(sorted(ROOT.glob(t+'_*.npz'))[-1],t+'best',90000)
if __name__=='__main__':
    if sys.argv[1]=='fixed':runsearch('staticset_261231_1718','fixedpass',5,40,3)
    else:runsearch('stopset_261231_1717','slidepass',6,18,2)

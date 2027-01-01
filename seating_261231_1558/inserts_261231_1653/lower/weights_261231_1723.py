"""Search for a weighted lower certificate using maximal jointly admissible groups."""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
from search_261231_1654 import members
import sys, time
from pathlib import Path
import json

def masks(G):
    n=len(G)
    A=[int.from_bytes(a.tobytes(),'little') for a in np.packbits(~(G|np.eye(n,dtype=bool)),axis=1,bitorder='little')]
    def walk(inside,chosen,excluded):
        if not inside:
            if not excluded: yield chosen
            return
        candidates=inside|excluded
        pivot=max(members(candidates),key=lambda j:(inside&A[j]).bit_count())
        for j in members(inside&~A[pivot]):
            bit=1<<j
            yield from walk(inside&A[j],chosen|bit,excluded&A[j])
            inside^=bit
            excluded|=bit
    yield from walk((1<<n)-1,0,0)

def optimum(G):
    indices=[];ptr=[0]
    for k,row in enumerate(masks(G)):
        indices.extend(members(row))
        ptr.append(len(indices))
        if k>50000:return np.zeros(len(G))
    C=csr_matrix((np.ones(len(indices)),indices,ptr),shape=(len(ptr)-1,len(G)))
    res=linprog(-np.ones(len(G)),A_ub=C,b_ub=np.ones(C.shape[0]),method='highs-ds', options={'threads':1})
    assert res.success
    return res.x
def greedy(A,rng):
    n=len(A)
    b=(1<<n)-1
    result=[]
    while b:
        options=list(members(b))
        noise=3+len(options)*rng.uniform(0,.1)
        i=max(options,key=lambda j:(b&A[j]).bit_count()+noise*rng.random())
        result.append(i);b&=A[i]
    return result
def run(filename,ntries,seed):
    src=np.load(filename)
    G=np.unpackbits(src['A'],axis=1)[:,:len(src['ids'])].astype(bool)
    ids=src['ids']
    assert np.array_equal(G,G.T) and not G.diagonal().any()
    rng=np.random.default_rng(seed)
    A=[int.from_bytes(a.tobytes(),'little')for a in np.packbits(G,axis=1,bitorder='little')]
    starter=[]
    if 'moving' in filename:
        starter=[24,131,598,1030,1047,3386,4442,7542,7634,7833,7855,10453,10962]
    else:
        for path in Path('.').glob('all_axes_22*.json'):
            starter.extend(json.loads(path.read_text())['ids'])
    best=np.flatnonzero(np.isin(ids,starter))
    top=0
    start=time.monotonic()
    for k in range(ntries):
        if len(best)>80:
            candidate=rng.choice(best,70,replace=False)
        else:candidate=best
        extras=greedy(A,rng)+rng.choice(len(ids),12,replace=False).tolist()
        pool=np.unique(np.r_[candidate,extras])
        weights=optimum(G[np.ix_(pool,pool)])
        take=weights>1e-7
        score=weights.sum()
        if score>top+1e-6 or (score>=top-1e-6 and take.sum()<len(best)):
            top=score
            best=pool[take]
            print(round(time.monotonic()-start,1),k,round(top,6),len(best),ids[best].tolist(),flush=True)
    print('done',flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))

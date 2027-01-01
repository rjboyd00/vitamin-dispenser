"""Construct cliques. A separate small verifier checks geometric witnesses and needs no optimizer."""
from pathlib import Path
from itertools import permutations,product
from functools import lru_cache
from math import gcd
import random,sys,time
import numpy as np
from numba import njit
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'library'))
from catalog_261231_1610 import Catalog
PERM=np.array(list(permutations(range(3))))
SIGNS=np.array(list(product((-1,1),repeat=3)))
TOL=.0001
@lru_cache(maxsize=4)
def grid(n):
    q=[p for p in product(range(n+1),repeat=3) if gcd(*p)==1]
    return np.asarray(sorted(q,key=lambda p:(max(p),sum(p))))
def normals(v,n=2):
    """Resolve displacement to opposite corners along a family of plane normals."""
    a=grid(n)/np.ptp(v,axis=0)
    a/=np.linalg.norm(a,axis=1)[:,None]
    directions=(a[:,None,:]*SIGNS[None,:,:]).reshape(-1,3)
    A=(v@directions.T).max(axis=0)
    B=(v@((directions*np.array([1,1,-1])).T)).max(axis=0)
    score=(A+B).reshape(len(a),-1)
    return a,score,directions.reshape(len(a),-1,3)

@njit
def boxfit(v,d,box,a,m,T):
    for j in range(m):
        l=box[a[j,0]]-d[v,0]
        w=box[a[j,1]]-d[v,1]
        h=box[a[j,2]]-d[v,2]
        if min(l,w,h)<0:continue
        if l>d[v,0]+T or w>d[v,1]+T or h>d[v,2]+T:return True
    return False
@njit
def oblique(v,d,box,a,m,P,T):
    for j in range(m):
        l=box[a[j,0]]-d[v,0]
        w=box[a[j,1]]-d[v,1]
        h=box[a[j,2]]-d[v,2]
        if min(l,w,h)<0:continue
        for k in range(P.shape[1]):
            if P[v,k,0]*l+P[v,k,1]*w+P[v,k,2]*h>P[v,k,3]+T:return True
    return False
@njit
def graph(d,P,allow,perm,m,T,presort=False):
    n=len(d)
    G=np.zeros((n,n),dtype=np.uint8)
    base=d.copy()
    if presort:
        for i in range(n):base[i]=np.sort(base[i])[::-1]
    box=np.zeros(3)
    for i in range(n):
        for j in range(i):
            for k in range(3):
                box[k]=max(base[i,k],base[j,k])+allow-2*T
            if (boxfit(i,d,box,perm,m,T) or boxfit(j,d,box,perm,m,T)
                or oblique(i,d,box,perm,m,P,T) or oblique(j,d,box,perm,m,P,T)):
                G[i,j]=G[j,i]=1
    return G

def members(mask):
    while mask:
        v=mask & -mask
        yield v.bit_length()-1
        mask ^= v

def hunt(G,ids,reps=3000,seed=42,prior=None):
    rng=random.Random(seed)
    n=len(G)
    adj=[int.from_bytes(a.tobytes(),'little')for a in np.packbits(G,axis=1,bitorder='little')]
    def possible(C):
        s=(1<<n)-1
        for i in C:s &= adj[i]
        return s
    def fill(C):
        a=possible(C)
        while a:
            m=a.bit_count()
            if m>300:
                options=[]
                for _ in range(1800):
                    i=rng.randrange(n)
                    if (a>>i)&1:
                        options.append(i)
                        if len(options)>=100:break
                if len(options)<30:options=rng.sample(list(members(a)),80)
            else:options=list(members(a))
            noise=rng.random()**3*.12
            v=max(options,key=lambda u:(adj[u]&a).bit_count()+rng.random()*(.95+m*noise))
            C.append(v)
            a&=adj[v]
        return C
    C=best=[]
    if len(prior):
        C=[list(ids).index(i)for i in prior]
        assert all(G[i,j]for i in C for j in C if i!=j)
    for t in range(reps):
        if not t:base=C
        elif t%170==0:base=[rng.randrange(n)]
        elif t%19==0:base=rng.sample(best,rng.randint(len(best)//2,len(best)-1))
        else:base=rng.sample(C,max(0,len(C)-rng.randint(1,4)))
        alt=fill(base)
        if len(alt)>=len(C) or rng.random()<.05:C=alt
        if len(C)>len(best):
            best=C
            print('best',len(best),t,sorted(int(ids[i])for i in best),flush=True)
        if t%20==0:C=best
    return sorted(int(ids[i])for i in best)

def candidates(lib,res):
    d=np.array([np.ptp(lib.vertices(i),axis=0)[[2,0,1]] for i in range(len(lib.rows))])
    if res<1:return np.arange(len(d))
    a=np.log2(d-.5)
    _,index=np.unique((a*res).round(),axis=0,return_index=True)
    extras=[r['id']for r in lib.rows if r['shape'] in ('triangle','diamond','square','pentagon')or r['selected'] or min(r['width_mm'],r['thickness_mm'])<2]
    return np.union1d(index,extras)

def solve(res,allow,rot,ngrid,reps,prior=(),presort=False):
    start=time.monotonic()
    lib=Catalog(extended=True)
    ids=np.union1d(candidates(lib,res),np.asarray(prior,int))
    dims=[];P=[]
    for i in ids:
        v=lib.vertices(i).astype(float)[:,[2,0,1]]
        dims.append(np.ptp(v,axis=0))
        a,g,_=normals(v,ngrid)
        P.append(np.column_stack((a,g.min(1))))
    print('shapes',len(ids),len(a),'generated in',round(time.monotonic()-start,1),flush=True)
    G=graph(np.array(dims),np.array(P),allow,PERM,rot,TOL,presort)
    print('density',round(float(G.mean()),3),round(time.monotonic()-start,1),flush=True)
    out=hunt(G,ids,reps,prior=prior)
    print('done',len(out),round(time.monotonic()-start,1),out,flush=True)
    return out

if __name__=='__main__':solve(int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),presort='sort' in sys.argv)

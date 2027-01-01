"""Offline geometric bound for centered convex interchangeable inserts, in mm."""
import argparse, csv, itertools, sys, time
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'library'))
from catalog_261231_1610 import Catalog

DELTA=.25
CORNERS=np.array(list(itertools.product([-.25,.25],repeat=3)))
FRACTION=.999999
def volumes(v, f):
    a,b,c=v[f].transpose(1,0,2)
    norm=np.cross(b-a,c-a)
    proj=abs(norm).sum(0)/4
    span=np.ptp(v,axis=0)
    vol=abs((a*norm).sum())/6 if False else np.abs((a*norm).sum(1)).sum()/6
    split=vol+.5*proj.sum()+.25*span.sum()+.125
    straight=(proj[1]+.5*(span[0]+span[2])+.25)*(span[1]+.5)
    return vol,split,(straight+split)/2,straight,np.prod(span+.5)

def hull(v, mode):
    h=ConvexHull(v)
    w=volumes(v,h.simplices)
    assert abs(w[0]-h.volume) < 1.e-8 * w[0]
    return v[h.vertices],w[mode]

def make_data():
    lib=Catalog(extended=True)
    vertices=[lib.vertices(i).astype(float) for i in range(len(lib.rows))]
    norm=np.array([a for a in itertools.product(range(-2,3),range(3),range(-2,3)) if np.gcd.reduce(a)==1],float)
    norm/=np.linalg.norm(norm,axis=1)[:,None]
    supports=np.array([np.max(v@norm.T,axis=0) for v in vertices])
    vals=np.array([volumes(v,lib.faces(i)) for i,v in enumerate(vertices)])
    assert np.max(abs(vals[:,0]-[r['volume_mm3'] for r in lib.rows]))<1e-4
    return lib,vertices,vals,np.log(supports+DELTA*np.abs(norm).sum(axis=1))

class Sweep:
    def __init__(self,library,mode,order='small'):
        self.lib,self.v,self.val,self.h=library
        self.vol=self.val[:,0]
        self.cap=self.vol*2*FRACTION
        self.cost=self.val[:,mode]
        self.mode=mode
        self.order=order
        assert np.all(self.cost<self.cap)
        self.groups=[]

    def greedy(self):
        n=len(self.vol)
        mask=np.ones(n,bool)
        order=np.argsort(self.vol)
        if self.order=='large':order=order[::-1]
        for seed in order:
            if not mask[seed]:continue
            mask[seed]=False
            ids=np.flatnonzero(mask & (self.cost<self.cap[seed]) & (self.cap>self.cost[seed]))
            d=np.maximum(self.h[ids]-self.h[seed],0)
            penalty=.70*d.max(axis=1)+2.3*d.mean(axis=1)
            amount=np.log(np.minimum(self.cap[seed],self.cap[ids])/self.cost[seed])
            score=penalty/amount
            ids=ids[np.argsort(score)]
            low=0
            high=len(ids)+1
            core=self.v[seed]
            cap=self.cap[seed]
            cost=self.cost[seed]
            mid=np.searchsorted(np.sort(score),.61)
            while high>low+1:
                mid=min(max(mid,low+1),high-1)
                extra=ids[low:mid]
                cap2=min(cap,self.cap[extra].min())
                core2,cost2=hull(np.vstack([core]+[self.v[i] for i in extra]),self.mode)
                if cost2 < cap2:
                    low,core,cap,cost=mid,core2,cap2,cost2
                    mid=min((low+high)//2,low*2)
                else:
                    high=mid
                    mid=(low+high)//2
            members=np.r_[seed,ids[:low]]
            mask[members]=False
            self.groups.append([members,core,cost,cap])
        return self

    def merge(self, tries=6):
        groups=sorted(self.groups,key=lambda t:len(t[0]))
        n=len(groups)
        sup=np.array([self.h[g[0]].max(axis=0) for g in groups])
        prices=np.array([g[2] for g in groups])
        caps=np.array([g[3] for g in groups])
        for j,(idx,core,cost,cap) in enumerate(groups):
            mask=(prices<cap)&(caps>cost)
            mask[:j+1]=False
            ids=np.flatnonzero(mask)
            d=np.maximum(sup[j]-sup[ids],0)
            score=(.7*d.max(axis=1)+2.3*d.mean(axis=1))/np.log(np.minimum(caps[ids],cap)/prices[ids])
            for k in ids[np.argsort(score)[:tries]]:
                idx2,core2,cost2,cap2=groups[k]
                verts,price=hull(np.vstack([core,core2]),self.mode)
                if price<min(cap2,cap):
                    prices[k]=price
                    caps[k]=min(cap2,cap)
                    sup[k]=np.maximum(sup[j],sup[k])
                    groups[k]=[np.r_[idx2,idx],verts,price,caps[k]]
                    groups[j]=None
                    break
        self.groups=[g for g in groups if g is not None]
        return self

if __name__=='__main__':
    start=time.time()
    data=make_data()
    print(len(data[0].rows),'loaded',time.time()-start,flush=True)
    for mode in [1,2]:
        for strategy in ['small','large']:
            sw=Sweep(data,mode,strategy).greedy()
            print('mode',mode,strategy,len(sw.groups),'greedy',time.time()-start,flush=True)
            sw.merge()
            print('mode',mode,strategy,len(sw.groups),'merged',time.time()-start,flush=True)


"""Containment in the nominal Ø44 pocket. Screen closed envelopes independently from delivery."""
import csv, gzip, sys, itertools, math, tempfile, subprocess, ctypes as ct
from pathlib import Path
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'throat_270101_1212'))
from spacer_270101_1212 import lib
I=D.parents[1]/'inserts_261231_1653'
class Envelope:
    def __init__(self):
        self.rows=lib.base.rows+[lib.cases[i] for i in lib.additional]
        self.ids=[r['id'] for r in self.rows]
        self.base=len(lib.base.rows)
        v=[lib.vertices(i).astype(float)for i in self.ids]
        self.first=np.cumsum([0]+[len(q)for q in v[:-1]])
        self.v=np.concatenate(v)[:,[2,0,1]]
        self.low=np.minimum.reduceat(self.v,self.first,axis=0)
        self.dims=np.maximum.reduceat(self.v,self.first,axis=0)-self.low
        self.sizes=np.array([[r[k+'_mm'] for k in ('length','width','thickness')]for r in self.rows])
        self.l,self.w,self.t=self.sizes.T
        self.where=np.repeat(np.arange(len(self.rows)),[len(q)for q in v])
        self.v-=self.low[self.where]
        self.v[:,:2]-=.5*self.dims[self.where,:2]
        self.x=np.abs(self.v[:,1])
        self.z=self.v[:,2]
        core=np.load(I/'cores_261231_1657.npy')
        assert np.allclose(core[:,:3],self.dims[:self.base])
        self.axes=np.ascontiguousarray(np.sort(core[:,:3]*core[:,3:])[:,::-1])
        self.floor_limit=self.max_floor(.55)
    def max_floor(self,margin):
        return np.minimum.reduceat(np.sqrt((22-margin)**2-self.x**2)-self.z,self.first)
    def hardware(self,name):
        # Actual input dimensions use the design metadata, not the extent after tessellation.
        l=self.l+1.2
        w=np.full_like(l,9.6)
        f=np.full_like(l,12.95)
        if name=='upper':l.fill(24.75)
        if name not in ('upper','end'):
            high=math.sqrt(21.8**2-4.58**2)-self.t-.55
            if name=='crown':high=np.floor(self.floor_limit*10)/10
            f=np.where(high>14.4,high,12.95)
            if name!='unribbed':w=np.where((self.w<=6.31)&(f>14.4),self.w+1.05,9.6)
        mask=self.l+1.2<=20.75
        if name in ('2074','9013','7962'):
            idx=self.ids.index(int(name))
            l.fill(l[idx]);w.fill(w[idx]);f.fill(f[idx]);mask[:]=True
        return l,w,f,mask
    def flat(self,l,w,f):
        # A centered flat blank rests on the floor with 0.25 lateral, end, slope and crown allowances.
        slope=np.minimum.reduceat(self.z-self.x,self.first)+f-9.595
        radial=self.max_floor(.25)-f
        return ((l-self.dims[:,0]>=.50-1e-8)&(w-self.dims[:,1]>=.50-1e-8)&
            (slope>=.25*math.sqrt(2))&(radial>=0))
    def pairs(self,l,w,f):
        # Disjoint axis-aligned envelopes. Their corners must clear every chamfer, wall, and the circular rim.
        out=np.full(len(l),'',dtype='U20')
        for order in itertools.permutations(range(3)):
            d=self.dims[:,order]
            for axis,way in enumerate(('tandem','across','stack')):
                length,width,height=d.T.copy()
                p=[length,width,height]
                p[axis][:]=p[axis]*2+.06
                z0=f+.03
                ok=((l>=length+.06)&(w>=width+.06)&(z0-width/2>=9.595+.03*math.sqrt(2))&
                    ((z0+height)**2+(width/2)**2<21.97**2))
                out[(out=='')&ok]=''.join('LWT'[q]for q in order)+'_'+way
        return out
    def exclude(self,l,w,f):
        # Sufficient test only for complete containment in the stated, uninterrupted spans.
        box=np.ascontiguousarray(np.sort(np.column_stack((l,w,22-f))[:self.base])[:,::-1])
        counts=np.zeros(self.base,dtype=np.int32)
        self.check(self.base,self.axes.ctypes.data,box.ctypes.data,6000,24,counts.ctypes.data)
        return np.r_[counts>0,np.zeros(len(l)-self.base,bool)]
    def run(self):
        names=['upper','end','unribbed','combined','crown','2074','9013','7962']
        rec=[dict(row=i,shape=r['shape'])for i,r in zip(self.ids,self.rows)]
        totals=[]
        for name in names:
            l,w,f,valid=self.hardware(name)
            flat=self.flat(l,w,f)&valid
            pair=self.pairs(l,w,f)
            ruled=self.exclude(l,w,f)
            assert not np.any((pair!='')&ruled)
            code=np.where(~valid,'mount',np.where(~flat,'no_flat',
                np.where(pair!='','pair',np.where(ruled,'excluded','unresolved'))))
            count=Counter(code)
            print(name,count,'fits',sum(flat),flush=True)
            totals.append(dict(model=name,n=len(l),flat=sum(flat),**{k:count[k] for k in ['mount','no_flat','pair','excluded','unresolved']}))
            for j,r in enumerate(rec):
                r[name]=code[j]
                r[name+'_pair']=pair[j] if valid[j] else ''
                if name in ('combined','crown'):
                    for k,a in zip(('length','width','floor'),(l,w,f)):
                        r[name+'_'+k]=round(a[j],5)
        for stem,table in [('coverage',totals),('containment',rec)]:
            path=D/(stem+'_270101_1248.csv'+('.gz'if table is rec else ''))
            with (gzip.open if table is rec else open)(path,'xt') as out:
                wr=csv.DictWriter(out,fieldnames=list(table[0]));wr.writeheader();wr.writerows(table)
        for i in (2074,9013,7962):print(rec[self.ids.index(i)])
    def evaluate(self):
        with tempfile.TemporaryDirectory()as tmp:
            obj=Path(tmp)/'core_270101_1248.dylib'
            subprocess.run(['clang++','-std=c++17','-O3','-dynamiclib',str(I/'rotations_261231_1656.cpp'),'-o',str(obj)],check=True)
            self.check=ct.CDLL(str(obj)).check
            self.check.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p]
            self.check.restype=None
            self.run()

if __name__=='__main__':Envelope().evaluate()

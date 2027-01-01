"""Offline geometric bound for centered convex interchangeable inserts, in mm."""
import csv, itertools, sys, time
from pathlib import Path
from datetime import datetime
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
    vol=np.abs((a*norm).sum(1)).sum()/6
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
    vals=np.array([volumes(v,ConvexHull(v).simplices) for v in vertices])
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

    def greedy(self, p=2, passes=(1.,1.), weighting=0):
        """Choose smallest remaining item as anchor. Rank candidates by normalized
        increase of directional support. Grow each pocket by a maximal feasible
        prefix of this list, update the hull, rescore, then repeat.
        """
        n=len(self.vol)
        mask=np.ones(n,bool)
        order=np.argsort(self.vol,kind='stable')
        if self.order=='hard':order=np.argsort(self.cap/self.cost,kind='stable')
        for seed in order:
            if not mask[seed]:continue
            mask[seed]=False
            members=np.array([seed])
            core=self.v[seed]
            cap=self.cap[seed]
            cost=self.cost[seed]
            support=self.h[seed]
            for frac in passes:
                ids=np.flatnonzero(mask & (self.cost<cap) & (self.cap>cost))
                if not ids.size:break
                d=np.maximum(self.h[ids]-support,0)
                penalty=(d**p).mean(axis=1)**(1/p) if p<20 else d.max(axis=1)
                amount=np.log(np.minimum(cap,self.cap[ids])/cost)
                score=3*penalty/amount
                if weighting:
                    score+=weighting*np.log(self.cost[ids]/cost)/amount
                perm=np.argsort(score,kind='stable')
                ids,score=ids[perm],score[perm]
                low=0
                high=len(ids)+1
                mid=np.searchsorted(score,.65*frac)
                base=cost
                while high>low+1:
                    mid=min(max(mid,low+1),high-1)
                    extra=ids[low:mid]
                    cap2=min(cap,self.cap[extra].min())
                    core2,cost2=hull(np.vstack([core]+[self.v[i] for i in extra]),self.mode)
                    if cost2 < base+frac*(cap2-base):
                        low,core,cap,cost=mid,core2,cap2,cost2
                        mid=min((low+high)//2,low*2)
                    else:
                        high=mid
                        mid=(low+high)//2
                if low:
                    members=np.r_[members,ids[:low]]
                    mask[members]=False
                    support=np.maximum(support,self.h[ids[:low]].max(axis=0))
                elif frac==1.:break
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


def mirrored(v):
    neg=v*[1,-1,1]
    return np.array_equal(v[np.lexsort(v.T)],neg[np.lexsort(neg.T)])

def certify(sw):
    pockets=[]
    all_verts=[]
    assignment=np.full(len(sw.vol),-1,int)
    for j,(ids,core,price,cap) in enumerate(sw.groups):
        assert (assignment[ids]<0).all() and len(np.unique(ids))==len(ids)
        assignment[ids]=j
        points=np.vstack([sw.v[i] for i in ids])
        h=ConvexHull(points)
        kern=points[h.vertices]
        full=(kern[:,None,:]+CORNERS[None,:,:]).reshape(-1,3)
        if sw.mode==2:
            xz=full[:,[0,2]]
            lip=full[ConvexHull(xz).vertices].copy()
            lip[:,1]=full[:,1].max()
            full=np.vstack((full,lip))
        shell=ConvexHull(full)
        vertices=full[shell.vertices]
        all_verts.append(vertices)
        plane=shell.equations
        normal=plane[:,:3]
        shifted=plane[:,3]+DELTA*np.abs(normal).sum(1)
        # Support function of a box provides an exact plane test for all 8 copies.
        worst=max(np.max(np.max(v@normal.T,axis=0)+shifted)
                  for v in np.array_split(points,len(points)//2048+1))
        assert worst<=1.e-7,(j,worst)
        smallest=ids[sw.vol[ids].argmin()]
        limit=2*sw.vol[smallest]
        assert abs(price-shell.volume)<1.e-8*price,(j,price,shell.volume)
        assert shell.volume < limit*FRACTION + 1.e-9
        box=np.ptp(vertices,axis=0)
        pockets.append(dict(pocket_id=j,geometries=len(ids),smallest_id=smallest,
            width_mm=box[0],thickness_mm=box[1],length_mm=box[2],
            volume_mm3=shell.volume,twice_minimum_mm3=limit,
            unused_volume_mm3=limit-shell.volume,ratio=shell.volume/limit,
            worst_support_residual_mm=worst,vertices=len(vertices)))
    assert np.all(assignment>=0)
    return pockets,all_verts,assignment

def write_csv(file,rows):
    with file.open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)

def export(data,sw1,sw2,stamp):
    lib,v,val,_=data
    assert all(mirrored(w) for w in v)
    manifest={}
    assignments={}
    arrays={}
    for name,sw in [('split',sw1),('draw',sw2)]:
        pockets,verts,a=certify(sw)
        manifest[name]=dict(count=len(pockets),singletons=sum(row['geometries']==1 for row in pockets),
                           worst_ratio=max(row['ratio'] for row in pockets),
                           worst_support_residual_mm=max(row['worst_support_residual_mm'] for row in pockets))
        write_csv(HERE/f'{name}_{stamp}.csv',pockets)
        assignments[name]=a
        arrays[name+'_vertices']=np.vstack(verts)
        arrays[name+'_offsets']=np.r_[0,np.cumsum(list(map(len,verts)))]
    with (HERE/f'cavities_{stamp}.npz').open('xb') as f:
        np.savez_compressed(f,**arrays)
    rows=[]
    for i,r in enumerate(lib.rows):
        rows.append(dict(id=i,mesh_id=r['mesh_id'],shape=r['shape'],width_mm=r['width_mm'],
              thickness_mm=r['thickness_mm'],length_mm=r['length_mm'],mesh_mm3=val[i,0],
              single_split_mm3=val[i,1],single_draw_mm3=val[i,2],single_prism_mm3=val[i,3],
              single_box_mm3=val[i,4],box_fails=int(val[i,4]>=2*val[i,0]),
              prism_fails=int(val[i,3]>=2*val[i,0]),split=assignments['split'][i],draw=assignments['draw'][i]))
    write_csv(HERE/f'assignment_{stamp}.csv',rows)
    write_csv(HERE/f'cases_{stamp}.csv',[dict(case_id=r['case_id'],id=r['id'],
              split=assignments['split'][r['id']],draw=assignments['draw'][r['id']]) for r in lib.cases])
    subgroups=[]
    for label in sorted(set(r['shape'] for r in rows))+['thin_2mm','fails_box','all']:
        ids=np.array([i for i,r in enumerate(rows) if r['shape']==label
            or label=='all' or (label=='thin_2mm' and r['thickness_mm']<=2)
            or (label=='fails_box' and r['box_fails'])])
        subgroups.append(dict(group=label,geometries=len(ids),
             box_failures=sum(rows[i]['box_fails'] for i in ids),prism_failures=sum(rows[i]['prism_fails'] for i in ids),
             split_pockets=len(set(assignments['split'][ids])),draw_pockets=len(set(assignments['draw'][ids])),
             worst_single_split=max(val[ids,1]/(2*val[ids,0])),worst_single_draw=max(val[ids,2]/(2*val[ids,0]))))
    write_csv(HERE/f'families_{stamp}.csv',subgroups)
    print(manifest,flush=True)
    print(*subgroups[-3:],sep='\n')

def witnesses(sw):
    """Explicit witnesses for the aligned centered model. Presence in a clique
    means the common offset hull of every pair reaches or exceeds its volume cap.
    Testing only a subset can weaken the bound, never strengthen it.
    """
    chain=[]
    for i in np.argsort(sw.vol):
        if not chain or sw.cost[i]>2*sw.vol[chain[-1]]+1.e-7:
            chain.append(i)
    candidates=set(chain)
    for ids,core,cost,cap in sw.groups:
        candidates.add(ids[sw.vol[ids].argmin()])
        candidates.add(ids[sw.vol[ids].argmax()])
        candidates.add(ids[(sw.cost[ids]/sw.vol[ids]).argmax()])
        # Furthest from parent group in the log support metric.
        candidates.add(ids[np.linalg.norm(sw.h[ids]-sw.h[ids].mean(axis=0),axis=1).argmax()])
    def compatible(i,j):
        lim=2*min(sw.vol[i],sw.vol[j])+1.e-7
        if max(sw.cost[i],sw.cost[j])>lim:return False
        return hull(np.vstack((sw.v[i],sw.v[j])),sw.mode)[1]<=lim

    witnesses=[]
    for i in sorted(candidates,key=lambda i:(sw.vol[i],i)):
        if not any(compatible(i,j) for j in reversed(witnesses)):
            witnesses.append(i)
    return chain,witnesses

def run():
    start=time.time()
    data=make_data()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    choices=[]
    for mode in [1,2]:
        sw=Sweep(data,mode,'hard' if mode==1 else 'small').greedy(4.,(1.,1.)).merge()
        print('built',mode,len(sw.groups),time.time()-start,flush=True)
        choices.append(sw)
        chain,wits=witnesses(sw)
        print('bounds',mode,len(chain),len(wits),time.time()-start,flush=True)
        name=['split','draw'][mode-1]
        write_csv(HERE/f'witness_{name}_{stamp}.csv',[
            dict(id=i,volume_chain=int(i in chain),aligned_clique=int(i in wits),
                 mesh_mm3=sw.vol[i],offset_mm3=sw.cost[i]) for i in sorted(set(chain+wits))])
    export(data,*choices,stamp)

if __name__=='__main__':run()


"""Check moving solids against one another, fixed pieces, and the full drum sweep.
Amounts are in millimeters. A strict separation on any one fixed axis suffices.
"""
from pathlib import Path
import sys,numpy as np,csv
from datetime import datetime
from scipy.spatial import ConvexHull
from itertools import combinations
from functools import lru_cache
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
sys.dont_write_bytecode=True
from channel_261230_1533 import cases
from feed_261230_1530 import shape
TOL=2e-5

def dirs(a):
    a=np.array(a)
    n=np.linalg.norm(a,axis=1)
    a=a[n>1e-8]/n[n>1e-8,None]
    rows=np.arange(len(a))
    a*=np.sign(a[rows,abs(a).argmax(axis=1)])[:,None]
    return np.unique(a.round(9),axis=0)

@lru_cache(maxsize=None)
def features(b):
    v=np.frombuffer(b,dtype=np.float64).reshape(-1,3)
    h=ConvexHull(v)
    pairs={}
    for s,n in zip(h.simplices,h.equations[:,:3]):
        for i,j in zip(s,np.roll(s,1)):pairs.setdefault(tuple(sorted((i,j))),[]).append(n)
    e=dirs([v[i]-v[j] for (i,j),(a,b) in pairs.items() if np.linalg.norm(a-b)>1e-6])
    return dirs(h.equations[:,:3]),e

def axes(p,q):
    np_,ep=features(p.tobytes())
    nq,eq=features(q.tobytes())
    return dirs(np.vstack((np_,nq,np.cross(ep[:,None,:],eq[None,:,:]).reshape(-1,3))))

def matrix(k,c):
    # Offset = V[0] + V[1]*sin(theta) + V[2]*cos(theta).
    v=np.zeros((3,3))
    if k==1 or k==2:
        factor=-1 if k==2 and c.phase==-1 else 1
        v[1,1]=c.ry*factor;v[2,2]=c.rz*factor
    if k==3:v[0,2]=c.lift/2;v[2,2]=-c.lift/2
    if k==4:v[0,1]=c.push/2;v[2,1]=-c.push/2
    return v

def projected(p,q,d,u):
    pv=p@u.T;qv=q@u.T
    a=qv.min(0)-pv.max(0)
    b=pv.min(0)-qv.max(0)
    f=d@u.T
    rad=np.hypot(f[1],f[2])
    lo=np.minimum(f[0]-rad,0.)
    hi=np.maximum(f[0]+rad,0.)
    return a,b,f,max((a+lo).max(),(b-hi).max())

def compare(p1,p2,c):
    p=np.array(p1['vertices'],float);q=np.array(p2['vertices'],float)
    d=matrix(p2['move'],c)-matrix(p1['move'],c)
    if p1['rotor'] or p2['rotor']:
        # Bound the full sweep by the solid's radial extent and unchanged Y interval.
        assert p2['rotor']
        r=np.hypot(q[:,0],q[:,2]).max()
        q=np.array([[-r,q[:,1].min(),-r],[r,q[:,1].max(),r]])
        u=np.eye(3)
        *_,gap=projected(p,q,d,u)
        if gap<=TOL:raise ValueError('rotor needs an additional swept-volume check')
        return gap,None,None
    *_,gap=projected(p,q,d,np.eye(3))
    if gap>TOL:return gap,None,None
    a,b,f,gap=projected(p,q,d,axes(p,q))
    if gap>=-TOL:return gap,None,None
    t=np.linspace(0,2*np.pi,720,endpoint=False)
    delta=f[0]+np.sin(t)[:,None]*f[1]+np.cos(t)[:,None]*f[2]
    sep=np.maximum(a+delta,b-delta).max(axis=1)
    return gap,-sep.min(),float(np.mean(sep<-TOL))

def survey(names):
    records=[];details=[]
    for name in names:
        c=cases[name]
        for drum in ['H22','H24']:
            walls=shape(name,drum)
            for group in sorted({s['move'] for s in walls}-{0}):
                subset=[(i,s) for i,s in enumerate(walls) if s['move']==group]
                other=[(i,s) for i,s in enumerate(walls) if s['move']!=group]
                check=Counter();gaps=[];deepest=0.
                for i,a in subset:
                    for j,b in other:
                        gap,depth,fraction=compare(a,b,c)
                        if gap>TOL:
                            check['clear']+=1;gaps.append(gap)
                            continue
                        if gap>=-TOL:
                            state='touch_or_trace'
                        elif depth>TOL:
                            state='overlap';deepest=max(deepest,depth)
                        else:
                            state='unresolved'
                        check[state]+=1
                        details.append(dict(design=name,drum=drum,group=group,index=i,role=a['role'],other_group=b['move'],
                            other_index=j,other_role=b['role'],status=state,axis_bound_mm=round(gap,6),
                            max_axis_depth_mm=round(depth,6) if depth is not None else '',sample_share=fraction))
                assert sum(check.values())==len(subset)*len(other)
                records.append(dict(design=name,drum=drum,group=group,role=subset[0][1]['role'],comparisons=sum(check.values()),
                    separated=check['clear'],touch=check['touch_or_trace'],overlap=check['overlap'],unresolved=check['unresolved'],
                    min_positive_axis_gap_mm=round(min(gaps),6),max_axis_depth_mm=round(deepest,6)))
    return records,details
if __name__=='__main__':
    suffix=datetime.now().strftime('%y%m%d_%H%M')
    names=list(cases) if '--all' in sys.argv else list(cases)[:list(cases).index('side_still')+1]
    records,details=survey(names)
    for name,rows in [('bounds',records),('intersections',details)]:
        path=HERE/f'{name}_{suffix}.csv'
        with path.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        print(path)
    print('distinct warnings',Counter((r['role'],r['other_role'],r['status']) for r in details))
    for r in records:
        if r['drum']=='H24' and (r['overlap'] or r['design'] in ('orbit','both')):print(*r.values())

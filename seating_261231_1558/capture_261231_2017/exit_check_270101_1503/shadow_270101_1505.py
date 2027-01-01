"""Convert archived pose inputs into optical signals using convex hull intersections."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist
from scipy.spatial.transform import Rotation
OUT=Path(__file__).resolve().parent
AXES=np.arange(-6.,6.01,2.)
ROWS=np.array([-32.,-33.5])
ALIGN=[0.,-.50,.50]
def intervals(t):
    p=np.diff(np.r_[0,np.asarray(t,dtype=np.int8),0])
    return np.flatnonzero(p>0),np.flatnonzero(p<0)
def make(e,d):
    k=str(e.event)
    v=d[k+'vertices']
    idx=d[k+'index']
    q=d[k+'q']
    n=q.shape[1]
    tri=ConvexHull(v)
    chord=pdist(v[tri.vertices]).max()
    edges=np.unique(np.sort(np.vstack([tri.simplices[:,[i,(i+1)%3]]for i in range(3)]),axis=1),axis=0)
    la,lb=edges.T
    spans=np.full((len(idx),n,2,2),np.nan)
    bits=np.zeros((len(idx),n,2,len(ALIGN)),np.uint8)
    loY,hiY=np.inf,-np.inf
    for j in range(n):
        pts=q[:,j]
        use=np.flatnonzero(abs(pts[:,2]+33.)<np.linalg.norm(v,axis=1).max()+3)
        if len(use)==0:continue
        p=pts[use]
        xyz=v@Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix().transpose(0,2,1)+p[:,None,:3]
        for h,z in enumerate(ROWS):
            sel=(xyz[:,:,2].min(axis=1)<=z)&(xyz[:,:,2].max(axis=1)>=z)
            where=use[sel]
            if len(where)==0:continue
            a=xyz[sel]
            loY=min(loY,np.min(a[:,:,1]));hiY=max(hiY,np.max(a[:,:,1]))
            za=a[:,la,2];zb=a[:,lb,2];cross=(za-z)*(zb-z)<=0
            f=np.divide(z-za,zb-za,out=np.zeros_like(za),where=cross&(za!=zb))
            x=np.where(cross,a[:,la,0]+f*(a[:,lb,0]-a[:,la,0]),np.nan)
            lo=np.nanmin(x,axis=1);hi=np.nanmax(x,axis=1)
            spans[where,j,h]=np.c_[lo,hi]
            for c,shift in enumerate(ALIGN):
                # A single point ray travels along Y at the given X and Z.
                intercept=(lo[:,None]<=AXES+shift)&(hi[:,None]>=AXES+shift)
                bits[where,j,h,c]=intercept@(1<<np.arange(7))
    assert loY>=-40 and hiY<=40,(e.event,loY,hiY)
    full=np.isfinite(spans[:,:,:,0])
    active=full.any(axis=(1,2))
    if active.any():
        i0=idx[active][0];i1=idx[active][-1]+1
    else:i0=0;i1=1
    f=np.zeros((i1-i0,n,2),bool)
    f[idx[active]-i0]=full[active]
    js,ends=intervals(f[:,:,0].any(axis=1))
    truth=f[:,:,0].any(axis=0)
    if e.archived:
        assert len(js)==e.old_runs and (ends[-1]-js[0])*.25==e.old_span
        if len(js)>1:assert float(e.old_open)==(js[1]-ends[0])*.25
    row=e._asdict();row.update(chord_mm=chord,bodies_visible=int(truth.sum()),hull_volume=tri.volume,
        full_runs=len(js),full_span_ms=.25*(ends[-1]-js[0])if len(js)else 0,
        visible_y_min=loY if active.any()else '',visible_y_max=hiY if active.any()else '')
    return row,{k+'index':idx[active],k+'bits':bits[active],k+'spans':spans[active]}
if __name__=='__main__':
    events=pd.read_csv(OUT/'replay_270101_1504.csv')
    assert len(events)==262 and events.archived.sum()==53
    rows=[];data={}
    with np.load(OUT/'outlet_270101_1504.npz')as d:
        for r in events.itertuples(index=False):
            row,a=make(r,d)
            rows.append(row);data.update(a)
    obs=pd.DataFrame(rows)
    print(pd.crosstab(obs.lower,obs.bodies_visible))
    print(obs[['visible_y_min','visible_y_max']].replace('',np.nan).agg(['min','max']))
    obs.to_csv(OUT/'observed_270101_1505.csv',index=False,mode='x')
    with open(OUT/'shadow_270101_1505.npz','xb')as f:np.savez_compressed(f,**data)

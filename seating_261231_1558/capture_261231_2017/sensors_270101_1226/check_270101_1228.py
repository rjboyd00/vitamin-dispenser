"""Convex ray clipping on the original rigid solids in millimeters."""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from pathlib import Path
import csv,gzip,json
D=Path(__file__).resolve().parent
def data(i,arm):
    return json.load(gzip.open(D/f'geom_{i}_{arm}_270101_1227.json.gz','rt'))
def hits(vertices,axis,points,lower,upper):
    # Halfspaces n dot x + b <= 0. Reject if clipped axial interval is empty.
    eq=ConvexHull(vertices).equations
    a=eq[:,axis];b=eq[:,3,None]+np.delete(eq[:,:3],axis,axis=1)@np.array(points).T
    lo=a< -1e-9;hi=a>1e-9
    u=np.maximum(lower,(-b[lo]/a[lo,None]).max(0));v=np.minimum(upper,(-b[hi]/a[hi,None]).min(0))
    return (u<v)&(b[~(lo|hi)]<1e-8).all(0)
def static(geo):
    fixed=[(p['id'],np.array(p['v']))for p in geo if p['b']==0]
    for x in [-3.,0,3.]:
        obs=[j for j,v in fixed if hits(v,1,[[x,22.4]],-19.201,19.201)[0]]
        assert obs==[18,19],obs
    assert not any(hits(v,1,[[-32.8,23.85],[32.8,23.85]],-14,14).any()for _,v in fixed)
    drum=max(np.linalg.norm(np.array(z['v'])[:,[0,2]],axis=1).max() for z in geo if z['b']==4)
    assert drum<22.0001
    teeth=max(np.array(z['v'])[:,1].max()for z in geo if z['b'] in(2,3))
    assert teeth+2.7< -22.
    for y in [-7.275,-4.275]:
        for z,parts in [(22.4,[24,27,50,53]),(25.75,[25,51])]:
            obs=[j for j,v in fixed if hits(v,0,[[y,z]],-32.,32.)[0]]
            assert obs==parts,(obs,parts)
    for p in geo:
        if p['b']in (5,6):
            v=np.array(p['v']);sgn=np.sign(v[:,0].mean())
            assert np.allclose(np.abs(v[:,0]).max(),36)and np.allclose(np.abs(v[:,0]).min(),5.05)
            for d,event in [(0.,True),(3.19,True),(3.21,False),(3.4,False)]:
                assert hits(v-[d*sgn,0,0],1,[[sgn*32.8,23.85]],-14,14)[0]==event
    return round(drum,4),round(teeth+2.7,4)
RAYS=[[x,z]for z in (22.25,22.40,22.55)for x in (-3.,-.15,0.,.15,3.)]
def inspect(item,geo):
    r=item['row']
    row={k:r[k]for k in ('case','shape','load','rep','us','outcome','exits','gate_closed','gap_160','turn_highest','at_turn','held','pose','seed')}
    if not item['poses']:return row
    v=np.array(next(p['v']for p in geo if p['b']==7))
    for pos in item['poses'][-1:]:
        poses=np.array(pos)
        a=np.zeros(len(RAYS),bool)
        for x in poses[7:]:
            vertices=v@Rotation.from_quat(x[[4,5,6,3]]).as_matrix().T+x[:3]
            if vertices[:,2].min()<=22.55 and vertices[:,2].max()>=22.25:
                a|=hits(vertices,1,RAYS,-15.2,15.2)
        both=bool(poses[5,0]>3.2 and -poses[6,0]>3.2)
        row.update(jaws_clear=int(both),center=int(a[7]),three=int(a[[5,7,9]].any()),center_all=int(a[[1,2,3,6,7,8,11,12,13]].all()),center_any=int(a[[1,2,3,6,7,8,11,12,13]].any()),ready=int(both and not a[7]),high=int(float(r['turn_highest']or 0)>22.0))
    return row
if __name__=='__main__':
    for case in (2074,9013):
        for arm in ('stock','spacer','shelf','inside'):print(case,arm,static(data(case,arm)))
    geos={str(i):data(i,'shelf')for i in (2074,9013)}
    rows=[]
    for name in ('starts_270101_1227.jsonl','extra_270101_1228.jsonl'):
        for line in (D/name).read_text().splitlines():
            item=json.loads(line);rows.append(inspect(item,geos[item['row']['case']]))
    for us in ('125','62.5'):
        for i in geos:
            g=[r for r in rows if r['case']==i and r['us']==us and 'ready'in r]
            print(us,i,len(g),'high, hit, missed 1 ray, missed 3 rays, extra, both clear, accepted by geometry, high slipped past',sum(r['high']for r in g),sum(r['center']for r in g),sum(r['high']and not r['center']for r in g),sum(r['high']and not r['three']for r in g),sum(not r['high']and r['center']for r in g),sum(r['jaws_clear']for r in g),sum(r['ready']for r in g),sum(r['high']and r['ready']for r in g))
    if len(rows)==160:
        with (D/'rays_270101_1228.csv').open('w')as f:
            w=csv.DictWriter(f,fieldnames=list(max(rows,key=len)));w.writeheader();w.writerows(rows)

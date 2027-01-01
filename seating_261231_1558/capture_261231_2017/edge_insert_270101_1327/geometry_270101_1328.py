"""Screen edge-on clearance with conservative diametral print, alignment, and pair allowances."""
from pathlib import Path
import sys,csv,gzip
D=Path(__file__).resolve().parent
L=D.parent/'landing_270101_1307'
sys.path.insert(0,str(D.parents[1]/'inserts_261231_1653'))
from polish_261231_1659 import hullcheck,check,e,raw,lib,np
ids=sorted({int(q['case']) for q in csv.DictReader(gzip.open(L/'local_270101_1319.csv.gz','rt')) if q['insert']=='7962'})
assert len(ids)==20
def configurations():
    return [(6.77,16.103460535539504)]+[(w,z)for w in (5.4,5.5,5.6,5.8,6.,6.77)for z in (15.0,15.15,15.3,15.45,15.6)]
def fit(i,w,f,tol):
    v=lib.vertices(i).astype(float)
    lo=v.min(axis=0);hi=v.max(axis=0)
    width,thick,length=hi-lo
    assert np.allclose([length,width,thick],raw[i])
    x,t,y=(v-(lo+hi)/2).T
    side=(w-thick-tol)/2
    end=(15.48-length-tol)/2
    radial=min(22-np.hypot(t,f+width/2+sign*x).max()for sign in (-1,1))-.295-tol
    flat_radial=min(22-np.hypot(x,f+thick/2+sign*t).max()for sign in (-1,1))-.295-tol
    box=np.sort(np.array([15.48,w,22-f])+tol)[::-1].copy()
    cert='ellipsoid' if check(e[i:i+1],box,18000,26)[0]>0 else 'hull' if hullcheck(i,[box],18000,27)[0]>0 else 'unresolved'
    return dict(case=i,shape=lib.rows[i]['shape'],width_mm=width,thickness_mm=thick,length_mm=length,channel=w,floor=f,slack=tol,
        side=side,end=end,radial=radial,edge_ok=bool(min(side,end)>=.25-1e-6 and radial>=.25-1e-6),
        flat_ok=bool(min((w-width-tol)/2,end)>=.25-1e-6 and flat_radial>=.25-1e-6),pair=cert)
if __name__=='__main__':
    data=[]
    for w,z in configurations():
        rows=[fit(i,w,z,.10) for i in ids];data+=rows
        print(w,z,sum(q['pair']!='unresolved' for q in rows),sum(q['edge_ok']and q['pair']!='unresolved' and q['shape']!='capsule' for q in rows),sum(q['flat_ok']for q in rows),[q['case']for q in rows if q['shape']!='capsule'and(not q['edge_ok']or q['pair']=='unresolved')],flush=True)
    with open(D/'geometry_270101_1328.csv','x')as f:
        a=csv.DictWriter(f,fieldnames=list(data[0]));a.writeheader();a.writerows(data)

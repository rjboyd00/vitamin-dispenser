"""Compare loaded STL triangle sections directly to compiled contact-mesh widths."""
from mapping_270101_1440 import *
from inserts_270101_1439 import cap,STAMP
from functools import lru_cache

@lru_cache(None)
def mesh(name):
    triangles=cap.trimesh.load(str(D/f'{name}_{STAMP}.stl')).triangles
    base=triangles[:,0]
    vectors=triangles[:,1:]-base[:,None]
    q=vectors[:,:,1:].transpose(0,2,1)
    mask=abs(np.linalg.det(q))>1.e-7
    return base[mask],vectors[mask],np.linalg.inv(q[mask])

def opening(name,y,z):
    base,v,inv=mesh(name)
    ab=(inv@((np.array([y,z])-base[:,1:])[...,None])).squeeze(2)
    keep=(ab.min(1)>-1.e-8)&(ab.sum(1)<1+1.e-8)
    x=(base[:,0]+(ab*v[:,:,0]).sum(1))[keep]
    return min(x[x>0])-max(x[x<0])

with (D.parent/'roll_feed_270101_1328/profiles_270101_1440.csv').open()as f:
    rows=[r for r in csv.DictReader(f)if r['panel']in ('C','D','E')]
assert len(rows)==680
lib=Catalog()
out=[]
seen=set()
for r in rows:
    i=int(r['case'])
    p=lib.vertices(i).astype(float)
    toe=next(t for t in TOES if metrics(p,Rib(t,True))[0]>=.16-1e-6)
    rib=Rib(toe,r['exact']=='True')
    z=float(r['height'])
    compiled=float(r['compiled'])
    measured=[opening(rib.name,y,z)for y in (-12.10,-4.57,3.005)]
    err=max(abs(s-compiled)for s in measured)
    assert err<2.e-5
    seen.add((i,r['panel'],toe))
    out.append(dict(**r,part=rib.name,stl_low_y=measured[0],stl_mid_y=measured[1],stl_high_y=measured[2],max_abs_error_mm=err))
print(Counter((t[1],t[2])for t in seen),max(r['max_abs_error_mm']for r in out))
with (D/'alignment_270101_1441.csv').open('x')as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)

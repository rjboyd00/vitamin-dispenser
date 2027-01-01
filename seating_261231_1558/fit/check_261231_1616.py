"""Independent pose validation against actual hull planes, plus complete row checks.
Requires SciPy and NumPy. No simulation or solver changes.
"""
from collections import Counter
from itertools import product, groupby
from scipy.spatial import ConvexHull
from apertures_261231_1613 import Catalog, ROOT, HERE, ARMS, GATES, load
import numpy as np
import gzip, csv

# Separating planes of the nine rotor pieces in the as-saved stock geometry.
PLANES=[]
for p in load('stock','bare'):
    if p['rotor']:
        v=np.array(p['vertices'])
        eq=ConvexHull(v).equations
        # Also allow a coordinate-axis separator at a convex corner (the flared lip).
        n=np.vstack((np.eye(3),-np.eye(3)))
        extra=np.column_stack((n,-(v@n.T).max(0)))
        PLANES.append(np.unique(np.vstack((np.round(eq,9),extra)),axis=0))
assert len(PLANES)==9


def independent(body,typ):
    """Try all listed rolls and crosswise counterparts using direct rigid rotations.
    For any claimed witness, require a separating plane against every rotor solid.
    """
    for a in (0,np.pi/2,np.pi,3*np.pi/2):
        c,s=np.cos(a),np.sin(a)
        v=body @ np.array([[c,0,s],[s,0,-c],[0,1,0]])
        for yaw in ([0] if typ=='one' else [0,90]):
            q=v.copy()
            if yaw:q[:,[0,1]]=-v[:,[1,0]]*[1,-1]
            if typ!='one':
                dim={'end':1,'stack':2,'side':0}[typ]
                sep=np.zeros(3)
                sep[dim]=np.ptp(q[:,dim])*.5
                A,B=q-sep,q+sep
                assert A[:,dim].max()<=B[:,dim].min()+1e-6
                q=np.vstack([A,B])
            x,y,z=q.T
            off=max(12.95-z.min(), 9.595+np.max(abs(x)-z))
            if typ=='one' and z.min()+off>13.20001:continue
            q[:,2]+=off
            if abs(y).max()>12.37501 or np.hypot(x,z).max()>22.00001:continue
            if all(np.max((q@plane[:,:3].T).min(0)+plane[:,3])>=-1e-5 for plane in PLANES):
                return True
    return False


def main(extended=False,stamp='261231_1615'):
    catalog=Catalog(extended=extended)
    check=Counter()
    with gzip.open(HERE/f'fit_lookup_{stamp}.csv.gz','rt') as f:
        for key,items in groupby(csv.DictReader(f),lambda r:int(r['id'])):
            assert key==check['models']
            rows=list(items)
            assert [(r['transfer'],r['gate'])for r in rows]==list(product(ARMS,GATES))
            for j in range(1,12,3):
                assert all(rows[j][k]==rows[j+1][k] for k in rows[j] if k!='gate')
            base=rows[0]
            v=catalog.vertices(key).astype(float)
            assert np.allclose(np.ptp(v,axis=0),[float(base[k])for k in ['width_mm','thickness_mm','length_mm']],atol=5.1e-5)
            if base['drum_nominal']=='1':
                assert independent(v,'one'),key
                check['one']+=1
            if base['two'] not in ('not_shown','volume_excludes'):
                for typ in base['two'].split('+'):
                    assert independent(v,typ),(key,typ)
                    check[typ]+=1
                check['two']+=1
                check['one and two']+=int(base['drum_nominal'])
            if base['screen_six']=='1':
                assert all(r['allowance']!='none' and r['two']=='volume_excludes' for r in rows)
                diameter,length=float(base['width_mm']),float(base['length_mm'])
                a=np.degrees(np.arcsin(np.array([9.05-diameter,.25])/(length-diameter)))
                print(key,base['preferred_code'],'pitch limits, degrees',a.round(3))
            check['models']+=1
    assert check['models']==len(catalog.rows)
    print(check)


if __name__=='__main__':main()

"""Bound projections from the complete saved 64 kHz trajectories. No integration."""
from orbit_270101_1449 import *
import hashlib
def support(i,j,yz):
    # Max projection over all reported points equals that over their convex hull.
    def margin(n):
        return ((P[j]@n.T).min(0)-(P[i]@n.T).max(0)-(yz@n[:,1:].T).max(0)).max()
    a=margin(np.vstack([np.eye(3),-np.eye(3)]))
    if a<.49:
        v=(P[j][:,None,:]-P[i][None,:,:]).reshape(-1,3)
        a=max(a,margin(-ConvexHull(v).equations[:,:3]))
    return a
def run():
    rows=[]
    with (D/'replays_270101_1453.csv').open()as f:requests=list(csv.DictReader(f))
    profiles=[]
    for r in requests:
        a=np.load(D/f"rails{r['seed']}_270101_1453.npz")['phase_Ly_Lz_Ry_Rz']
        assert hashlib.sha256(a.tobytes()).hexdigest()==r['pose_sha256']
        for label,s in [('ly',1),('ry',3)]:
            actual=a[:,s:s+2]
            yz=actual[ConvexHull(actual).vertices]
            for k,values in GROUPS.items():
                items=[(support(i,j,yz),i,j)for i in RAILS[label]for j in values]
                gap,i,j=min(items)
                rows.append(dict(seed=r['seed'],case=r['case'],face=r['face'],side=label,
                    interface=k,gap_lower_mm=gap,closest_rail=i,other=j))
            assert -20.7-max(P[i][:,1].max()for i in RAILS[label])-yz[:,0].max()>1.24
            profiles.append(dict(seed=r['seed'],side=label,peak_error_time=0.))
        assert min(P[j][:,0].min()-P[i][:,0].max()for i in RAILS['ly']for j in RAILS['ry'])>2.7999
    for label in GROUPS:
        v=min(float(r['gap_lower_mm'])for r in rows if r['interface']==label)
        if v<1:print(label,v)
    assert min(r['gap_lower_mm']for r in rows)>.19999
    with (D/'recorded_bounds_270101_1454.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('samples',sum(int(r['position_samples'])for r in requests))
if __name__=='__main__':run()

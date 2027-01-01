"""Release a lone rigid triangle long edge down. Compare all arms at two steps."""
from deflector_270101_1136 import *
import approach_270101_1135 as at
arms=[control,*rollers,*passive]
selected=[9013,2800,10344,7469,10987]+[i for i in ids if i>=12717]
assert len(selected)==13 and all(i in ids for i in selected)
def angle(t):
    # Local y of the mesh is the thickness normal. Rotate by the recorded wxyz quaternion.
    w,x,y,z=t[:,12:16].T
    normal=np.vstack((2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w)))
    return np.degrees(np.arccos(np.clip(np.abs(native.TILT[2]@normal),0,1)))
def traced(*args):
    rows,ts,q=trial(*args);a=rows[0];t=ts[0][:,0];angles=angle(t)
    assert abs(angles[0]-(90.-abs(at.LEAN_DEG[q.rep])))<1.e-4
    entered=np.flatnonzero(t[:,5]>=0)
    idx=int(entered[0]) if len(entered) else len(t)-1
    nearly=(angles[:idx+1]<15)
    flat=int(len(nearly)>=10 and (np.convolve(nearly.astype(int),np.ones(10),'valid')>=10).any())
    a.update(edge_angle=round(angles[0],3),at_mouth=round(angles[idx],3) if len(entered) else '',flat10=flat,
        arrived_flat=int(len(entered)>0 and angles[idx]<15.),min_angle=round(angles[:idx+1].min(),3))
    return rows,ts,q
at.trial=traced
def assess(job):return at.clearance(job,arms)
def release(job):return at.approach(job,arms)
if __name__=='__main__':
    jobs=[(i,r,125)for i in selected for r in [681,682,683]]
    sweep('admission_270101_1137.csv.gz',assess,jobs,3)
    with gzip.open(OUT/'admission_270101_1137.csv.gz','rt')as f:
        ok=[(int(r['case']),int(r['rep']))for r in csv.DictReader(f)if int(r['admissible'])]
    print(len(ok),'admitted of',len(jobs))
    sweep('edge_270101_1137.csv.gz',release,[(i,r,u)for u in [125,62.5]for i,r in ok],5)


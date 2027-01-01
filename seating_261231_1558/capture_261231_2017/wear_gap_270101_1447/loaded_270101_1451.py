"""Screen spring-linkage errors from the completed runs. An unbounded pair is not a measured hit."""
from orbit_270101_1449 import *
import gzip
from collections import Counter
from scipy.integrate import quad
FILE='extreme_270101_1447.csv.gz'
STAMP='270101_1451'
AXES=np.vstack([np.eye(3),-np.eye(3)])
def emit(name,rows):
    if '--save'in sys.argv:
        with (D/f'{name}_{STAMP}.csv').open('x')as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read():
    with gzip.open(D.parent/'gentle_270101_1444'/FILE,'rt')as f: data=list(csv.DictReader(f))
    assert len(data)==468
    rows=[r for r in data if float(r['K_N_mm'])==6.]
    assert len(rows)==234 and len({r['seed']for r in rows})==39
    assert set(Counter((r['us'],r['face'])for r in rows).values())=={39}
    errors=np.array([[float(r[k])for k in ('error_y_mm','error_z_mm','tracking_mm')]for r in rows])
    assert (errors[:,2]+1e-8>=np.max(errors[:,:2],1)).all()
    assert (errors[:,2]<=np.linalg.norm(errors[:,:2],axis=1)+1e-8).all()
    print('peaks',errors.max(0))
    return rows,np.vstack((np.zeros((1,3)),errors))
def lower(i,j,A,errors):
    # Test all coordinate separating directions; add Minkowski normals where a box is too loose.
    # Minimize independently over cam phase and over the admissible error at both rails.
    def bound(n):
        gaps=(P[j]@n.T).min(0)-(P[i]@n.T).max(0)-np.linalg.norm(A@n.T,axis=0)
        axes=abs(n[:,1:])
        loss=np.minimum(errors[:,:2]@axes.T,errors[:,2,None]*np.linalg.norm(axes,axis=1))
        return (gaps-loss).max(1)
    val=bound(AXES)
    if min(val)<.49:
        delta=(P[j][:,None,:]-P[i][None,:,:]).reshape(-1,3)
        normals=-ConvexHull(delta).equations[:,:3]
        val=np.maximum(val,bound(normals))
    return val
def main():
    rows,e=read()
    detail=[{k:r[k]for k in 'seed case load rep us face K_N_mm error_y_mm error_z_mm tracking_mm link_peak_N'.split()}for r in rows]
    table=[]
    for side,label in [(1,'ly'),(-1,'ry')]:
        for name,g in GROUPS.items():
            pair=[(i,j)for i in RAILS[label]for j in g]
            vals=np.array([lower(i,j,motion(side),e)for i,j in pair])
            low=vals.min(0)
            assert low[0]>.19
            risk=low[1:]<1e-5
            cells=set(tuple(pair[t])for t in vals[:,1:].argmin(0)[risk])
            inspect_case=rows[int(np.argmin(low[1:]))]
            table.append(dict(side=label,interface=name,nominal_bound_mm=low[0],flex_bound_mm=min(low[1:]),
                cases_le_zero=int(risk.sum()),distinct_starts_le_zero=len({r['seed']for r,b in zip(rows,risk)if b}),
                at_risk_pairs=' '.join(f'{a}-{b}'for a,b in sorted(cells)),cases_le_010=int(sum(low[1:]<=.1)),
                worst_seed=inspect_case['seed'],worst_us=inspect_case['us'],worst_face=inspect_case['face']))
            if min(low[1:])<.5:
                print(label,name,round(low[0],6),round(min(low[1:]),6),risk.sum(),cells)
                for d,s in zip(detail,low[1:]):d[label+'_'+name.replace(' ','_')]=float(s)
    # Moving rails remain separated in X. Additional moving assemblies behind the entry
    # ramp (rotor, shaft, jaws) are separated along Y even with flex.
    nose=max(P[i][:,1].max()for i in sum(RAILS.values(),[]))+2.7
    shaft_clear=min(P[154][:,1])-nose-e[:,0].max()
    assert shaft_clear>.3
    for d in detail:d['flagged_interfaces']=' | '.join(k for k,v in d.items()if type(v)==float and v<=1e-5)
    bad=[d for d in detail if d['flagged_interfaces']]
    print('screen concerns',len(bad),'unique starts',len({r['seed']for r in bad}),'shaft clearance',shaft_clear)
    print(Counter((r['case'],r['load'],r['rep'])for r in bad))
    emit('dynamic_bounds',table);emit('tracking_budget',detail)
    # Rebate the stationary guide and its rear continuation only. A clipped convex
    # polytope consists of kept vertices and intersections with all cut edges.
    edited=[]
    for i in (79,80,93,94):
        pts=P[i];sign=np.sign(pts[0,0])
        side=sign*pts[:,0]-9.80
        assert (side<0).any() and (side>0).any()
        P[i]=np.vstack([pts[side>0],*[a-u*(b-a)/(v-u)for a,u in zip(pts,side)for b,v in zip(pts,side)if u<0<v]])
        P[i]=P[i][ConvexHull(P[i]).vertices]
    for side,t in [(1,'ly'),(-1,'ry')]:
        for name in ('outer guide','rear flank'):
            result=inspect(side,name,RAILS[t],GROUPS[name])
            assert abs(result['lower_mm']-.35)<1e-5
            edited.append(result)
    emit('relief',edited)
    # Yaw about a vertical axis through each rail's own bounding-box center. Norm displacement
    # is conservative for any point on that rail, even if its offset is not toward the guide.
    r=max(np.linalg.norm(np.ptp(np.vstack([P[i][:,:2]for i in ids]),axis=0)*.5)for ids in RAILS.values())
    budget=[]
    for angle in (0.,.1,.2):
        twist=2*r*np.sin(np.deg2rad(angle)/2)
        for trim in (0.,.15):
            for liner in (0.,.05,.10,.15,.20):
                for lateral in (0.,.05,.10):
                    for wobble in (0.,.05):
                        g=.20+trim-liner-lateral-wobble-twist
                        budget.append(dict(yaw_deg=angle,yaw_bound_mm=twist,recess_mm=trim,
                            liner_and_adhesive_mm=liner,combined_offset_mm=lateral,runout_mm=wobble,
                            outer_gap_bound_mm=round(g,6),allowance_until_contact_mm=round(max(0.,g),6)))
    emit('side_budget',budget)
    T=motion(1)[:,1:];frequency=18.
    P_rev=quad(lambda r:np.linalg.norm(displacement(r)@T),0,2*np.pi)[0]
    peak=np.linalg.svd(T,compute_uv=False).max()
    acceleration=peak*(2*np.pi*frequency)**2/1000
    result=dict(freq_Hz=frequency,curved_path_mm=P_rev,nominal_mean_speed_mm_s=P_rev*frequency,
            nominal_peak_speed_mm_s=peak*(2*np.pi*frequency),nominal_peak_acceleration_m_s2=acceleration,
            inertia_force_12g_N=.012*acceleration,rail_yaw_lever_mm=r,shaft_gap_after_Y_mm=shaft_clear)
    print(result)
    if '--save'in sys.argv:
        with (D/f'motion_{STAMP}.json').open('x')as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()

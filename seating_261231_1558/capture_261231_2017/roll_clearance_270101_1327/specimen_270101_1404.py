"""Two comparison inserts. Rebuild only into an empty output folder."""
from roll_270101_1330 import *
sys.path.insert(0,str(D.parent/'retained_270101_1226'))
import capture_270101_1228 as cap
from oval_270101_1238 import specimen, DIMS
TAG='270101_1404'
FLARES=(Profile('slim708',W,7.08,1.60),Profile('open732',W,7.32,1.60))

def jaw_extent(x,z,level=22.85):
    """Max abs X above jaw floor for a convex hull. Project to XZ and clip."""
    if z.max()<=level:return 0.
    q=np.c_[x,z]
    q=q[ConvexHull(q).vertices]
    a=max(abs(q[q[:,1]>level,0]))
    for (x0,z0),(x1,z1) in zip(q,np.roll(q,1,axis=0)):
        if (z0-level)*(z1-level)<0:
            a=max(a,abs(x0+(x1-x0)*(level-z0)/(z1-z0)))
    return a

def paths(s,p,angle):
    c=s.evaluate(p,angle)
    X,Y=s.poses(angle)
    _,dx=p.at(X,s.z)
    X=X+dx[:,None]
    Z=s.z+HEIGHT
    c['min_R22_sample_mm']=22-np.hypot(X,Z).max()
    c['max_abs_x_above_22p85_mm']=max((jaw_extent(X[i],Z[i])for i in np.where(Z.max(1)>22.85)[0]),default=0.)
    c['crosses_jaw_proxy']=c['max_abs_x_above_22p85_mm']>1.65
    return c

def make(p,s):
    parts,row,_=specimen()
    old=parts['insert']
    inner=p.opening*.5
    corners=[(W/2,HEIGHT),(EDGE,HEIGHT),(EDGE,21.28),(inner,21.28),(inner,HEIGHT+p.rise)]
    ribs=[cap.profile([(sign*x,z)for x,z in corners],-12.2,row.face)for sign in (-1,1)]
    base,_=cap.plug(DIMS)
    new=cap.single(base.fuse(*ribs))
    assert abs(new.cut(old).Volume())<1.e-5
    removed=old.Volume()-new.Volume()
    assert abs(removed-(p.opening-W)*FLOOR_RUN*(TOP-p.rise/2))<1.e-5
    parts['insert']=new
    fits=cap.nominal_fit(parts)
    access=cap.drill_access(parts['rotor'],new,parts['shaft'])
    lift=new.translate((0,0,.21)).intersect(parts['bolt'].translate((0,0,.10))).Volume()
    assert lift>1.e-5
    # Side-by-side copies on the floor. They have a 0.020 mm gap at the center plane.
    pair={}
    for side in [-1,1]:
        pts=np.c_[s.c+side*(s.t*.5+.010),s.length+(row.face-12.20)/2,HEIGHT+s.a-s.a.min()]
        pill=cap.hull(pts)
        wall=np.minimum(inner,W*.5+p.slope*(pts[:,2]-HEIGHT))
        pair[str(side)]=dict(outer_horizontal_gap_mm=float(min(wall-abs(pts[:,0]))),
            radial_protrusion_mm=np.hypot(pts[:,0],pts[:,2]).max()-22,
            rib_overlap_mm3=pill.intersect(new).Volume())
        assert (pair[str(side)]['rib_overlap_mm3']<1.e-5)==(inner>3.60)
        if inner>3.60:cap.no_overlap(pill,parts)
    result=dict(section_right_xz=corners,removed_mm3=removed,fit_mm=fits,bench_access=access,
        overlap_on_lift_mm3=lift,pair_4765_floor=pair)
    result['mesh']=cap.print_part('tongue_'+p.name,new)
    cap.assembly('reference_'+p.name,parts)
    return result

if __name__=='__main__':
    cap.HERE=D
    cap.STAMP=TAG
    lib=Catalog()
    shapes={i:Shape(lib,i) for i in cases()}
    out={}
    for p in FLARES:
        print('checking',p.name,flush=True)
        group=[paths(s,p,a)for a in sorted(set(YAWS+[-f for f in YAWS]))for s in shapes.values()]
        with (D/f'paths_{p.name}_{TAG}.csv').open('x')as f:
            w=csv.DictWriter(f,fieldnames=list(group[0]));w.writeheader();w.writerows(group)
        for a in YAWS:
            q=[r for r in group if r['yaw_deg']==a]
            print(a,min(r['min_side_clearance_lower_bound_mm']for r in q),sum(r['status']=='clear'for r in q),
                sum(r['min_R22_sample_mm']<0 for r in q),sum(r['crosses_jaw_proxy']for r in q),
                max(r['max_abs_x_above_22p85_mm']for r in q),flush=True)
        g={(r['model'],r['yaw_deg']):r for r in group}
        symmetry=max(abs(g[i,a]['min_side_clearance_lower_bound_mm']-g[i,-a]['min_side_clearance_lower_bound_mm'])for i in shapes for a in YAWS)
        print('symmetry error',symmetry)
        out[p.name]=make(p,shapes[4765])
        out[p.name]['max_signed_yaw_gap_difference_mm']=symmetry
        print(out[p.name]['pair_4765_floor'],flush=True)
    with (D/f'fit_{TAG}.json').open('x')as f: json.dump(out,f,indent=2)

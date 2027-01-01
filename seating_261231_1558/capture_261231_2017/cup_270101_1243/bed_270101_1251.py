"""Integral bed with under-journal closure. Alternative rigid spine over setback bed."""
import weigh_270101_1246 as w
from weigh_270101_1246 import box,solid,cq,np,json,HERE,sys,data
sys.path.insert(0,str(HERE.parent/'retained_270101_1226'))
from capture_270101_1228 import drive

def build():
    scene,rows=data()
    floor=rows[59]
    assert np.allclose(floor.min(0),[-16,-73.2,-2])and np.allclose(floor.max(0),[16,-21.675,1])
    bed=box(*zip(floor.min(0),floor.max(0)))
    x=(-16,16)
    low=box(x,(-23.675,-19.2),(-7,-5))
    web=box(x,(-23.675,-21.675),(-5,-2))
    wrap=solid(low.fuse(web))
    bare=solid(bed.fuse(wrap))
    tail=box(x,(-77.95,-73.2),(-1,1))
    combined=solid(bare.fuse(tail))
    profile=[(-77.95,1),(-28.95,1),(-28.95,23.40),(-21.675,23.40),(-21.675,27.20),
             (-28.95,25.35),(-77.95,18.88)]
    spine=solid(cq.Workplane('YZ',origin=(-1,0,0)).polyline(profile).close().extrude(2).val())
    full=solid(combined.fuse(spine))
    shaft=drive()
    distances={k:s.distance(shaft)for k,s in [('low',low),('web',web),('combined',full)]}
    assert np.isclose(distances['low'],1.) and np.isclose(distances['combined'],.975)
    # A conservative bounding box for every position of every moving tooth, also valid
    # for the Setback tail and the split tips, since none move laterally.
    moving=[np.array(v)for k,v in scene if k in ('ly','ry')]
    xmin=min(abs(v[:,0]).min()for v in moving)
    zmin=min(v[:,2].min()for v in moving)-1.25
    assert xmin>1.39999 and zmin>2.9499
    for s in [-1,1]:
        travel=box(sorted((1.4*s,9.45*s)),(-87.95,-22.025),(2.95,38))
        assert abs(travel.distance(full)-.4)<1.e-5
        assert abs(travel.distance(combined)-1.95)<1.e-5
        fixed_finger=box(sorted((3.65*s,6.70*s)),(-27.15,-21.675),(23.40,36))
        assert fixed_finger.distance(spine)>2.64999
    assert abs(spine.distance(box([-31,31],[-19.2,-15.2],[-31,24]))-2.475)<1e-5
    assert abs(wrap.intersect(bed).Volume())<1.e-5 and abs(wrap.distance(bed))<1e-5
    old_rear=box(*zip(rows[54].min(0),rows[54].max(0)))
    assert spine.intersect(old_rear).Volume()>0
    assert bare.intersect(old_rear).Volume()<1e-5
    # Setback pier, sill, flank and hood region stop at the plane of the added bed.
    rear=box([-31,31],[-81.95,-77.95],[-1,88])
    assert full.intersect(rear).Volume()<1e-5
    report=dict(shaft_clearance_mm=distances,blade_to_floor_mm=1.95,blade_to_spine_mm=.40,
                moving_x_min_mm=xmin,moving_z_min_mm=zmin,spine_yz_profile_mm=profile,
                stock_back_interference_with_setback_spine_mm3=spine.intersect(old_rear).Volume())
    return dict(closure_only=wrap,bed_stock=bare,bed_setback=combined,bed_spine=full),report

if __name__=='__main__':
    w.STAMP='270101_1251'
    parts,report=build()
    print(report)
    report['solids']={k:w.save_part(k,s)for k,s in parts.items()}
    with (HERE/f'bed_check_{w.STAMP}.json').open('x')as f:json.dump(report,f,indent=2)

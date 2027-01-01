"""Fixed wrap-around guard and manually locked transverse slide. Reference solids in mm."""
import weigh_270101_1246 as w
from weigh_270101_1246 import Cup,box,solid,cq,np,json,HERE,clear,data
from witness_270101_1247 import BEAMS,path
from itertools import product
STAMP='270101_1252'
def along_x(x,y,z,r):
    return cq.Solid.makeCylinder(r,x[1]-x[0],(x[0],y,z),(1,0,0))
def pin(x,r):
    return along_x(x,-32.45,-38.30,r)
def guard():
    parts=[box((-24.7,-20.7),(-29.7,29.7),(-40.6,-35.3))]
    for s in (-1,1):
        def span(a,b):return sorted((a*s,b*s))
        # Mount to the stock exterior plate faces via a measured 0.20 mm interface.
        parts+= [box((-24.7,17),span(25.7,29.7),(-40.6,-35.3)),
                 box((-12,6),span(25.7,29.7),(-35.3,-31.5)),
                 box((-12,6),span(19.4,29.7),(-32,-17)),
                 box((16,26.6),span(25.7,34.7),(-42.4,-33.4))]
    raw=solid(parts[0].fuse(*parts[1:]))
    slot=box((20.5,23.3),(-36,36),(-40.8,-35.0))
    eyes=[cq.Solid.makeCylinder(.75,84,(x,-42,z),(0,1,0))for x,z in BEAMS[:2]]
    fixed=solid(raw.cut(slot,pin((10,35),1.15),along_x((10,35),31.6,-38.3,.75),*eyes))
    tongue=box((20.7,23.1),(-34.7,33.2),(-40.6,-35.2))
    knob=box((20.7,29.6),(-41.9,-34.7),(-40.6,-35.2))
    blade=solid(tongue.fuse(knob).cut(pin((10,35),1.15)))
    # Simplified cylindrical keep-outs for one M2 x 14 screw and nut. Check actual parts.
    bolt=solid(pin((12.6,26.6),1).fuse(pin((26.6,29),2.1)))
    nut=solid(pin((13.6,16),2.5).cut(pin((12,17),1)))
    return dict(collar=fixed,slide=blade,bolt=bolt,nut=nut)
def tips():
    p={f'eye{j}_{s}':box([x-1,x+1],sorted([s*42,s*47]),[z-1,z+1])
       for j,(x,z)in enumerate(BEAMS)for s in (-1,1)}
    p['eye_slide_a']=box((11.5,14.5),(30.3,32.9),(-39.6,-37))
    p['eye_slide_b']=box((28,31),(30.3,32.9),(-39.6,-37))
    return p
def check():
    guardset=guard()
    c,b=guardset['collar'],guardset['slide']
    _,rows=data()
    frame={str(i):box(*zip(rows[i].min(0),rows[i].max(0))) for i in (56,57,93,119)}
    base={**guardset,**tips(),**frame}
    clear(base)
    for k in ['56','57']:assert np.isclose(c.distance(frame[k]),.2)
    # Apertures and moving interlock check. The measured ray is blocked by the slide when closed.
    for x,z in BEAMS:
        spot=path(x,z)
        assert min(spot.distance(a)for a in guardset.values())>=.59999
    lockbeam=along_x((14.5,28),31.6,-38.3,.15)
    assert abs(c.distance(lockbeam)-.60)<1e-5
    assert b.intersect(lockbeam).Volume()>.1 and b.translate((0,-4,0)).distance(lockbeam)>.6
    assert b.translate((0,-.35,0)).intersect(guardset['bolt']).Volume()>.01
    assert c.distance(pin((10,45),1.0))>.14999
    # With nut and bolt removed, check every point swept by the 60 mm transverse pull.
    sliding=[box((20.7,23.1),(-94.7,33.2),(-40.6,-35.2)),box((20.7,29.6),(-101.9,-34.7),(-40.6,-35.2))]
    for comp in sliding:
        for name,item in base.items():
            if name not in ('bolt','nut','slide'):assert abs(comp.intersect(item).Volume())<1.e-5,name
    opened={**frame,**tips(),'collar':c,'open':b.translate((0,-60,0))}
    results={}
    for z in [-58,-68]:
        cup=Cup(z)
        p=cup.parts()
        tray=p['rigid']
        margins=clear({**base,**{k:p[k]for k in ['rigid','seat','tape','pan']}})
        assert np.isclose(margins['collar_rigid'],1.1)and np.isclose(margins['slide_rigid'],1.1)
        # Include both guide play in X and maximum locator corner offsets.
        worst=99.
        for dx,dy in product([-.4,.4],repeat=2):
            q=tray.translate((dx,dy,0))
            worst=min(worst,c.distance(q),b.translate((-.2,0,0)).distance(q))
        assert np.isclose(worst,.50)
        # Counterfactual off-seat tests deliberately force overlap. A user could still lift or tilt.
        shifted=tray.translate((18,0,1.5))
        along_y=tray.translate((0,23,0))
        plus=shifted.intersect(b).Volume()
        side=along_y.intersect(c).Volume()
        assert min(plus,side)>1.
        up=box((-20,20),(-25,25),(cup.base,cup.top+1.5))
        pull=box((-20,84),(-25,25),(cup.base+1.5,cup.top+1.5))
        finger=[box((-10,74),sorted((s*24.6,s*38.6)),(-56,-44.5))for s in [-1,1]]
        free=min(obj.distance(s)for obj in [up,pull]for s in opened.values())
        hand=min(obj.distance(s)for obj in finger for s in opened.values())
        assert free>.69999 and hand>1.9
        results[str(z)]=dict(arm_clear_at_corners_mm=worst,nominal_air_mm=1.1,lifted_pull_mm=free,
            lowered_finger_minimum_mm=hand,obstructed_partial_x18_mm3=plus,obstructed_y23_mm3=side)
    details=dict(checks_by_floor=results,tip_ray_centres_xz=BEAMS,slide_ray_yz=[31.6,-38.3],spot_diameter_mm=.30,
        port_diameter_mm=1.5,guide_side_play_mm=.20,closed_limits_x_mm=[-1.1,1.30],closed_limits_y_mm=[-1.1,1.1],
        interfaces_y_mm=[-19.4,19.4],frame_gap_mm=.2,slide_travel_mm=60.,slide_sweep_y_mm=[-101.9,33.2])
    return guardset,details
def export():
    parts,results=check()
    print(results)
    w.STAMP=STAMP
    results['solids']={k:w.save_part(k,parts[k])for k in ('collar','slide')}
    a=cq.Assembly(name='guard')
    colors=dict(collar=(.19,.35,.46),slide=(.92,.59,.19),bolt=(.4,.45,.5),nut=(.5,.6,.66),cup=(.1,.55,.54))
    solids={**parts,**tips(),'cup':Cup().parts()['rigid']}
    for name,s in solids.items():a.add(s,name=name,color=cq.Color(*colors.get(name,(.72,.3,.19))))
    out=HERE/f'guard_{STAMP}.step'
    assert not out.exists()
    a.export(str(out))
    got={n.split('/')[-1]:s.moved(loc)for s,n,loc,col in cq.Assembly.load(str(out))}
    assert set(got)==set(solids)
    assert all(got[k].isValid()and abs(got[k].Volume()-solids[k].Volume())<1.e-4 for k in got)
    clear(got)
    with (HERE/f'guard_check_{STAMP}.json').open('x')as f:json.dump(results,f,indent=2)
if __name__=='__main__':export()

"""Possible cup position sensing on an independent fixture. No electrical package selected."""
from weigh_270101_1246 import Cup, box, data, housing, clear, HERE, cq, json
from itertools import product

STAMP='270101_1247'
# Optical path along Y. Pill detection is intentionally separate.
BEAMS=[(-18.60,-36.00),(18.60,-36.00),(12.,-34.25)]
def reserved():
    return {f'tip_{j}_{s}':box([x-2,x+2],sorted([s*42,s*47]),[z-2,z+2])
            for j,(x,z) in enumerate(BEAMS) for s in (-1,1)}
def path(x,z):
    return cq.Solid.makeCylinder(.15,84,(x,-42,z),(0,1,0))
def readout(study,dx,dy,dz):
    # Test the whole ideal spot inside or outside the projected opaque cup. No intensity model.
    states=[]
    for x,z in BEAMS:
        side=19.6-abs(x-dx)
        center_margin=min(side,z-dz-study.base,study.top+dz-z)
        if abs(dy)>42-24.6:
            # At least one end wall still spans the optical path within these shifted examples.
            assert min(abs(dy+s*23.8)for s in (-1,1))<40
        states.append('dark'if center_margin>.15 else 'light'if center_margin<-.15 else 'partial')
    return states
def assess(study,housing_parts):
    p=study.parts()
    tips=reserved()
    stationary={**housing_parts,**tips,**{k:p[k]for k in ('pan','tape','seat')}}
    clear(stationary)
    pull=box([-19.6,19.6+study.pull],[-24.6,24.6],[study.base,study.top+study.lift])
    fingers=[box((-10,10+study.pull),sorted([s*24.6,s*38.6]),(study.base+7,study.base+23+study.lift))for s in (-1,1)]
    handgap=min(f.distance(r)for r in tips.values()for f in fingers)
    assert handgap>3 and min(pull.distance(r)for r in tips.values())>17
    for x,z in BEAMS:
        b=path(x,z)
        for k,v in stationary.items():
            if k not in tips:assert b.distance(v)>0
    target=['dark','dark','light']
    for x,y,z in product([-.4,0,.4],[-.4,0,.4],[-.4,0,.4]):
        assert readout(study,x,y,z)==target
    examples={}
    for delta in [(0,0,0),(0,0,.8),(0,0,1.5),(18,0,1.5),(2,0,0),(0,23,0),(0,23,1.5)]:
        shape=p['rigid'].translate(delta)
        hits=readout(study,*delta)
        vol=[float(shape.intersect(path(*q)).Volume())for q in BEAMS]
        assert all((v>1.e-5)==(state!='light')for v,state in zip(vol,hits)),(delta,hits,vol)
        examples[str(delta)]=dict(pattern=hits,appears_seated=hits==target,locator_clash_mm3=shape.intersect(p['seat']).Volume())
    assert examples[str((0,23,0))]['locator_clash_mm3']>0
    return dict(dummy_tip_to_hand_mm=handgap,sample_states=examples)
if __name__=='__main__':
    _,raw=data()
    frame=housing(raw)
    info=dict(centers_xz_mm=BEAMS,spot_radius_mm=.15,tip_keepouts_y_abs_mm=[42,47],
              seating_checks=[assess(Cup(z),frame)for z in [-58,-68]])
    p=HERE/f'optics_{STAMP}.step'
    assert not p.exists()
    a=cq.Assembly(name='optional_optics_reservations')
    for k,v in reserved().items():a.add(v,name=k,color=cq.Color(.20,.33,.43))
    a.export(str(p))
    items={n.split('/')[-1]:s.moved(loc)for s,n,loc,col in cq.Assembly.load(str(p))}
    assert len(items)==6 and all(abs(s.Volume()-80)<1.e-6 for s in items.values())
    clear(items)
    with (HERE/f'witness_{STAMP}.json').open('x')as f:json.dump(info,f,indent=2)
    print(info['seating_checks'][0])

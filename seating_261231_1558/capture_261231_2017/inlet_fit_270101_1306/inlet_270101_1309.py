"""Stage on the existing two fork strokes. CAD in millimetres, nominal centers, contact studies only."""
import sys,json,io
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh
from itertools import combinations
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
STAMP='270101_1309'
sys.path.insert(0,str(HERE.parent/'retained_270101_1226'))
from capture_270101_1228 import box,hull,single,profile,cylinder,nominal_fit
from shifted_270101_1233 import stock,beam,PORTS
from throat_block_270101_1213 import Block
RAW=json.loads((ROOT/'flow/hardware_261231_1614.json').read_text())['stock_fork']
FAMILIES=dict(round9=(9,9,3.6),triangle15=(15,7,4.4),oval7962=(14.28,5.72,4.66))
SIGHTS=(-10.,-6.75)
def parts(k):
    return [np.asarray(row['vertices'])for row in RAW if row['id']==k]
def stockpart(k):return hull(parts(k)[0])
def sign_span(s,a,b):return sorted((s*a,s*b))
def ray(y,r=.15):
    return cq.Solid.makeCylinder(r,66,(-33,y,25.90),(1,0,0))
def side(s):
    wall=box(sign_span(s,4.875,31),(-12.675,12.675),(24.45,37))
    tools=[]
    for y in SIGHTS:
        a,b=sign_span(s,6.875,33)
        tools.extend([ray(y,.30),cq.Solid.makeCylinder(.70,b-a,(a,y,25.90),(1,0,0))])
    return single(wall.cut(*tools))
def jaw(s,kind='flat',stroke=0):
    x=5.05-stroke
    pts=[(x,22.85),(36-stroke,22.85),(36-stroke,24 if kind=='flat'else 24.2)]
    if kind=='flat':pts+=[(x,24.)]
    else:pts+=[(x+.70,24.2),(x,23.45)]
    shape=profile([(s*a,b)for a,b in pts],-12,12)
    if kind=='radius':
        selected=[]
        for e in shape.Edges():
            p=e.Center()
            if e.Length()>23.99 and abs(p.x)<6 and p.z>23.4:selected.append(e)
        assert len(selected)==2
        shape=shape.fillet(.16,selected)
    return single(shape)
def jaw_sweep(s,kind):
    # Sweeping the top to a conservative rectangle covers every phase including the curved option.
    return box(sign_span(s,1.65,36),(-12,12),(22.85,24. if kind=='flat'else 24.2))
def stopblock(L,W,T):
    ref=Block(L)
    body=[hull(v)for v in ref.parts.values()]
    z=24.+T+.95
    cap=box((-4.5,4.5),(-12.35,ref.front),(z,z+2.))
    return single(body[0].fuse(*body[1:],cap)),cap
def ramp(widen=False):
    base=stockpart(62)
    banks=[]
    for s,i in [(-1,63),(1,64)]:
        if not widen:banks.append(stockpart(i));continue
        v=np.array([[s*x,y,z]for y,c,f in [(-21.675,1.8,27.2),(-12.675,4.875,24)]
                    for x,z in ((c,f),(16.,f),(16.,f+1.2*(16-c)))])
        banks.append(hull(v))
    return single(base.fuse(*banks))
def gate_solid(travel=0,sweep=False):
    bottom=25.35+(0 if sweep else travel)
    shoulder=28.50+(0 if sweep else travel)
    foot=box((-1.4,1.4),(-15.10,-13.70),(bottom,28.50+travel))
    shaft=box((-4.2,4.2),(-16.0,-13.60),(shoulder,95+travel))
    return single(shaft.fuse(foot))
def bore():
    return box((-4.45,4.45),(-16.25,-13.35),(34.,100))
def validate():
    moved={}
    carrier=stock()
    L,R=side(-1),side(1)
    drum=cylinder(22,-14.8,14.8)
    platform=ramp()
    wide=ramp(True)
    cover=stockpart(67)
    relieved=single(cover.cut(bore()))
    finger=gate_solid(9.65,True)
    floorL=single(stockpart(71).fuse(hull(parts(69)[0])))
    floorR=single(stockpart(97).fuse(hull(parts(95)[0])))
    fixed={'inlet':carrier[1],'rear':carrier[0],'drum':drum,'left_guide':L,'right_guide':R,
           'left_land':floorL,'right_land':floorR,'stock_V':platform,'cover':relieved}
    note=dict(stationary_union_mm3={})
    # The original stock hardware contains overlaps. Fitting says nothing about how these are joined.
    for k,a in fixed.items():
        d=finger.distance(a)
        assert d>=.24999,(k,d)
        moved[k]=round(d,5)
    for piece in (platform,wide):
        for ray_x,z in PORTS:assert piece.distance(beam(ray_x,z))>.14
        assert finger.distance(piece)>.24
    for key,value in [('ramp_to_front_frame',carrier[1]),('ramp_to_overhead',cover)]:
        note['stationary_union_mm3'][key]=platform.intersect(value).Volume()
    note['gate_swept_distance_mm']=moved
    note['gate_to_wide_ramp_mm']=finger.distance(wide)
    note['unrelieved_cover_gate_clash_mm3']=cover.intersect(finger).Volume()
    assert note['unrelieved_cover_gate_clash_mm3']>1
    sample=gate_solid(9.65)
    assert np.isclose(sample.BoundingBox().zmin,35)
    entry={}
    for name,dims in FAMILIES.items():
        top,cap=stopblock(*dims)
        # Extend just the new roof upwards. Source module verifies the old block independently.
        sweep=box((-4.5,4.5),(-12.35,-12.375+dims[0]+1.20),(24.+dims[2]+.95,160))
        for a in list(fixed.values())+[finger,wide,stockpart(70),stockpart(96)]:
            assert sweep.distance(a)>.30-1.e-5
        assert top.distance(finger)>1.2
        entry[name]=dict(under_mm=cap.BoundingBox().zmin,entrance_mm=cap.BoundingBox().ymin,
                         installation_min_mm=min(a.distance(sweep)for a in fixed.values()),
                         ceiling_to_stop_blade_mm=cap.distance(finger))
        fixed[name]=top
        # Do not compare mutually exclusive stop blocks against one another.
        fixed.pop(name)
    note['hoods']=entry
    note['jaws']={}
    for kind in ('flat','bevel','radius'):
        swept=[jaw_sweep(s,kind) for s in (-1,1)]
        gaps={k:min(b.distance(a)for b in swept)for k,a in fixed.items()}
        assert min(gaps.values())>.24999,(kind,gaps)
        assert np.isclose(swept[0].distance(swept[1]),3.3)
        assert np.isclose(jaw(-1,kind).distance(jaw(1,kind)),10.1)
        for s in (-1,1):
            for t in [0.,1.7,3.4]:
                part=jaw(s,kind,t)
                assert part.cut(swept[(s+1)//2]).Volume()<1.e-5
        optical={str(x):min(q.distance(beam(x,z))for q in swept)for x,z in PORTS}
        assert min(optical.values())>.34999
        gap=min(min(b.distance(stopblock(*d)[0])for b in swept)for d in FAMILIES.values())
        note['jaws'][kind]=dict(sweep_gaps_mm=gaps,under_stop_mm=gap,raised_beam_mm=optical,
           nominal_open_mm=10.10,nominal_closed_mm=3.30,
           unmodified_upper_play_mm=25.10-swept[0].BoundingBox().zmax,
           revised_upper_play_mm=gaps['left_guide'],lower_play_mm=gaps['left_land'])
    note['crossbeam']={}
    for y in SIGHTS:
        optic=ray(y)
        gaps={k:optic.distance(a)for k,a in fixed.items()}
        assert min(gaps.values())>.14999,gaps
        earliest=min(optic.distance(jaw_sweep(1,k))for k in ('flat','bevel'))
        h=min(optic.distance(stopblock(*d)[0])for d in FAMILIES.values())
        assert earliest>1.54999 and h>1.9
        note['crossbeam'][str(y)]=dict(chamber_holes_mm=gaps,clearance_to_fork_mm=earliest,minimum_to_hood_mm=h)
    # End of the last moving tooth is -24.725 at rest, with only Y/Z degrees of freedom.
    ends=[max(v[:,1].max() for v in parts(i)if v[:,2].min()>4 and v[:,2].max()<34) for i in (60,61)]
    end=max(ends)+2.7
    assert np.isclose(end,-22.025)
    note['all_phase_stair_y_bound_mm']=dict(end=end,ramp=-21.675-end,gate=-16-end,fork=-12-end)
    return note
def write(name,s):
    target=HERE/f'{name}_{STAMP}.step'
    assert not target.exists()
    s.exportStep(str(target))
    q=single(cq.importers.importStep(str(target)).val())
    assert abs(q.Volume()-s.Volume())<1.e-4
    v,f=q.tessellate(.002,.048)
    vertices=np.array([p.toTuple()for p in v])
    vertices[:,2]-=vertices[:,2].min()
    raw=trimesh.Trimesh(vertices,f).export(file_type='stl')
    m=trimesh.load(io.BytesIO(raw),file_type='stl')
    assert m.is_volume and m.is_watertight and m.body_count==1 and m.is_winding_consistent
    assert abs(m.volume/q.Volume()-1)<.001
    target.with_suffix('.stl').open('xb').write(raw)
    return dict(watertight=True,volume_mm3=q.Volume(),extents_mm=m.extents.tolist())
def build(save):
    note=validate()
    designs={'stop_blade':gate_solid(),'slotted_cover':single(stockpart(67).cut(bore()))}
    for n,d in FAMILIES.items():designs['hood_'+n]=stopblock(*d)[0]
    for s,suffix in [(-1,'L'),(1,'R')]:
        designs['guide_'+suffix]=side(s)
        for k in ('flat','bevel','radius'):designs[k+'_'+suffix]=jaw(s,k)
    if save:
        note['solids']={k:write(k,v)for k,v in designs.items()}
        with (HERE/f'fit_{STAMP}.json').open('x')as f:json.dump(note,f,indent=2)
    print(json.dumps(note,indent=2))
if __name__=='__main__':build('--save'in sys.argv)

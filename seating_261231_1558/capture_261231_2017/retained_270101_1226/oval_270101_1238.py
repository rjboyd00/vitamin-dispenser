"""Fixed-width 7962 ribs on the retained L. Millimetres. Use the Isetta interpreter."""
import sys, subprocess, json
import numpy as np
import capture_270101_1228 as cap
from throat_block_270101_1213 import Block
from plug_270101_1216 import swept_clearance
sys.path.insert(0, str(cap.ROOT/'library'))
from catalog_261231_1610 import Catalog

STAMP='270101_1238'
DIMS=(14.28,5.72,4.66)
HALF=3.385
EDGE=4.58
TOP=21.28

def specimen():
    base, row=cap.plug(DIMS)
    ribs=[cap.box(sorted((s*HALF,s*EDGE)),[-12.20,row.face],[row.floor,TOP])for s in (-1,1)]
    part=cap.single(base.fuse(*ribs))
    added=2*(EDGE-HALF)*(row.face+12.20)*(TOP-row.floor)
    assert abs(part.Volume()-base.Volume()-added)<1e-5
    block=Block(DIMS[0])
    assert abs(block.front-row.face)<1e-7
    obj=[cap.hull(v)for v in block.parts.values()]
    top=cap.single(obj[0].fuse(*obj[1:]))
    assert abs(top.Volume()-sum(a.Volume()for a in obj))<1.e-5
    return dict(rotor=cap.machine(),insert=part,upper=top,**cap.hardware()),row,block

def catalog_check(parts,row):
    lib=Catalog()
    meta=lib.rows[7962]
    p=lib.vertices(7962).astype(float)
    assert meta['shape']=='oval' and np.allclose(np.ptp(p,0),np.roll(DIMS,-1))
    x,t,l=p.T
    y=l+(row.face-12.375)/2
    tests={}
    for pose,a,c in [('flat',x,-t),('on_edge',t,x)]:
        z=c-c.min()+row.floor
        specimen=cap.hull(np.stack((a,y,z),axis=1))
        cap.no_overlap(specimen,parts)
        radius=np.hypot(a,z).max()
        assert radius<22
        tests[pose]=dict(side_mm=HALF-abs(a).max(),radius_mm=radius,
            spare_radius_mm=22-radius,spare_radius_with_0295_offset_mm=22-radius-.295,
            shelf_contact_mm=specimen.distance(parts['insert']))
        assert tests[pose]['shelf_contact_mm']<1.e-6
    # Centered, flat vertical translation through the rib gap. Forks and feed excluded.
    L,W,T=DIMS
    sweep=cap.box([-W/2,W/2],[-11.775,-11.775+L],[row.floor,93])
    cap.no_overlap(sweep,parts)
    return tests

def run(save=False):
    parts,row,block=specimen()
    py=cap.ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
    scene=json.loads(subprocess.check_output([py,'-B',cap.SPACERS/'throat_block_270101_1213.py','--fixture']))
    a=parts['insert']
    pts=np.array([v.toTuple()for v in a.Vertices()])
    assert np.allclose(pts.min(0),[-EDGE,-12.20,5.90])
    assert np.allclose(pts.max(0),[EDGE,12.175,21.80])
    for sign in (-1,1):
        for y in (-12.20,row.face):
            for z in (row.floor,TOP):
                assert np.linalg.norm(pts-[sign*HALF,y,z],axis=1).min()<1e-5
    gaps=cap.nominal_fit(parts)
    assert abs(gaps['insert_bolt']-.1)<1.e-5
    access=cap.drill_access(parts['rotor'],a,parts['shaft'])
    assert access['nut_corners_mm']>access['nut_pocket_across_flats_mm']
    # Check straight positive capture, including bolt shifted up by its radial play.
    lifted=a.translate((0,0,.21))
    bolt=parts['bolt'].translate((0,0,.10))
    clash=lifted.intersect(bolt).Volume()
    assert clash>1.e-4
    check=dict(dims_mm=DIMS,face_mm=row.face,shelf_mm=row.floor,rib_height_mm=TOP-row.floor,
        rib_width_mm=EDGE-HALF,rib_length_mm=12.2+row.face,clear_width_mm=2*HALF,
        swept=swept_clearance(pts,scene),upper_insertion=block.validate(scene),
        full_rotor=cap.stock_limits(),access=access,fit_mm=gaps,straight_lift_021_overlap_mm3=clash,
        catalog_proxy=catalog_check(parts,row))
    if save:
        cap.STAMP=STAMP
        for name,key in [('tongue_oval7962','insert'),('block_oval7962','upper')]:
            check[key+'_mesh']=cap.print_part(name,parts[key])
        cap.assembly('assembly_oval7962',parts)
        with (cap.HERE/f'oval_check_{STAMP}.json').open('x')as f:json.dump(check,f,indent=2)
    print(json.dumps(check,indent=2))

if __name__=='__main__':run('--save'in sys.argv)

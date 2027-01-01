"""Envelope checks and STEP stock modifications, guide bores only, no sensor packages."""
from capture_270101_1228 import *
from math import hypot,sqrt
PORTS=[(0,22.65),(-3.50,22.35),(3.50,22.35)]
def beam(x,z,r=.15):
    return cylinder(r,-19.2,19.2,z).translate((x,0,0))
def stock():
    data=json.loads((ROOT/'flow/hardware_261231_1614.json').read_text())['stock_fork']
    rods=[cylinder(.30,-20,20,z).translate((x,0,0))for x,z in PORTS]
    journal=cylinder(4.10,-20,20)
    components={}
    for rec in data:
        i=rec['id']
        if i in (55,56,57,58,68,94):components[i]=hull(np.array(rec['vertices']))
    stock_a=components[56].fuse(components[55])
    stock_b=components[57].fuse(components[58],components[68],components[94])
    for s in [-1,1]:
        stock_b=stock_b.cut(box(sorted([15.5*s,20.5*s]),[-15.4,-12.0],[-2.,17.]))
    frames=[single(obj.cut(journal,*rods))for obj in (stock_a,stock_b)]
    shaft=drive()
    sweep=cylinder(22,-14.8,14.8)
    for obj in frames:
        assert abs(obj.distance(sweep)-.40)<1e-6 and abs(obj.distance(shaft)-.10)<1e-6
        for x,z in PORTS:assert abs(obj.distance(beam(x,z))-.15)<1.e-5
    return frames
def margins(frames):
    py=ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
    scene=json.loads(subprocess.check_output([py,'-B',SPACERS/'throat_block_270101_1213.py','--fixture']))
    result=[]
    for x,z in PORTS:
        gaps=[]
        for k,(kind,points)in enumerate(scene):
            v=np.array(points)
            if kind=='drum':
                bound=hypot(x,z)-22.-.15
            elif kind in ('gl','gr'):
                bound=v[:,2].min()-z-.15
            elif kind in ('ly','ry'):
                bound=-19.20-(v[:,1].max()+2.70)
            else:
                if k in (17,18,19,20,77,78):
                    # Scene wall 55/56,57/58 and left/right fixed rail. These are rebuilt.
                    assert (v[:,2].max()>20 and abs(v[:,1]).max()>=15.19)
                    continue
                lo=v.min(0);hi=v.max(0)
                # AABB is conservative for the x-z line; reject beyond carrier ends.
                bound=max(lo[1]-19.2,-19.2-hi[1],lo[2]-z-.15,z-hi[2]-.15,lo[0]-x-.15,x-hi[0]-.15)
                if bound<1.e-5:bound=hull(v).distance(beam(x,z))
            assert bound>1.e-5,(x,k,bound)
            gaps.append((float(bound),k))
        dshaft=sqrt(4.20**2+5.65**2-5.50**2)-4.20+.10
        result.append(dict(x=x,z=z,diameter_mm=.60,beam_diameter_assumed_mm=.30,
            other_parts_gap_lower_bound_mm=min(gaps)[0],revised_housing_gap_mm=float(min(s.distance(beam(x,z))for s in frames)),
            nominal_rotor_gap_mm=hypot(x,z)-22-.15,nominal_closed_fork_gap_mm=22.85-z-.15, conservative_fork_gap_if_mount_drifts_005_mm=22.85-z-.15-.05,ideal_journal_and_key_offset_bound_mm=dshaft,
            worst_gap_after_fit_allowances_mm=hypot(x,z)-22-.15-dshaft))
    return result
if __name__=='__main__':
    frames=stock()
    report=margins(frames)
    out=HERE/'carrier_shifted_270101_1233.step'
    assert not out.exists()
    a=cq.Assembly(name='reference_only')
    for name,s in zip(['downstream','inlet'],frames):a.add(s,name=name,color=cq.Color(.50,.63,.72))
    a.export(str(out))
    got={n.split('/')[-1]:s.moved(loc)for s,n,loc,c in cq.Assembly.load(str(out))}
    assert len(got)==2
    for k,obj in enumerate(got.values()):
        assert obj.isValid()
        for x,z in PORTS:assert abs(obj.distance(beam(x,z))-.15)<1.e-5
    print(report)
    (HERE/'sightlines_shifted_270101_1233.json').open('x').write(json.dumps(report,indent=2))

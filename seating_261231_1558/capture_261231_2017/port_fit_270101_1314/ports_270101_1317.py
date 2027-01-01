"""Lower sight clearance in mm. Retain all beam coordinates and the original raised CAD."""
from pathlib import Path
import csv,gzip,json,itertools,sys
import cadquery as cq
import numpy as np
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)
HERE=Path(__file__).resolve().parent
CAP=HERE.parent
STAMP='270101_1317'
RAYS=[(0.,22.65),(-3.5,22.35),(3.5,22.35)]
R=0.15
SHIFT=.295
def read_trials():
    rows=[]
    for src,field,value in [('shared_270101_1256','fixed','True'),('holdout_270101_1300','option','shared')]:
        with gzip.open(CAP/'clutch_270101_1243'/f'{src}.csv.gz','rt')as f:
            trials=[dict(row,panel=src)for row in csv.DictReader(f)if row[field]==value]
        assert len(trials)==432 and len({r['case']for r in trials})==36
        assert set(r['stress']for r in trials)=={'1'}
        rows+=trials
    assert len({r['seed']for r in rows})==864 and len({r['case']for r in rows})==72
    return rows

def crosscheck(rows):
    src=CAP/'landing_270101_1307/calibration_270101_1314.csv.gz'
    if not src.exists():return 'absent'
    try:
        with gzip.open(src,'rt')as f:confirmed=list(csv.DictReader(f))
    except EOFError:return 'in progress'
    if len(confirmed)!=864:return f'{len(confirmed)} present'
    ref={r['seed']:r for r in confirmed}
    for t in rows:
        assert all(ref[t['seed']][k]==t[k]for k in ['case','load','rep','pose','dx','dz','stress'])
    return 'all 864 matched'

def check(rows):
    x,z=np.array([[float(r['dx']),float(r['dz'])] for r in rows]).T
    data=[]
    reports=[]
    for bias in [0.,.10]:
        y=z+bias
        # Empty path, finite beam radius. Nearest distance to any allowed jaw position uses
        # the conservative swept rectangle X 1.65..36, Z 22.85..24.85 on each side.
        def fork(a,b):
            return np.hypot(np.maximum(1.65-abs(a),0),np.maximum(22.85-b,0))-R
        axes=[(a+x,b+y)for a,b in RAYS]
        rotor=np.min([np.hypot(a,b)-22-R-SHIFT for a,b in axes],0)
        gates=np.min([fork(a,b)for a,b in axes],0)
        pos=np.hypot(x,y)
        if not bias:
            for i,row in enumerate(rows):
                item={k:row[k]for k in ('panel','seed','case','load','rep','us','dx','dz')}
                data.append(dict(item,offset_mm=pos[i],small_mm=.30-R-pos[i],large_mm=.50-R-pos[i],
                         drum_mm=rotor[i],fork_mm=gates[i],free_at_1mm=bool(min(.50-R-pos[i],rotor[i],gates[i])>0)))
        for d in ([.6,.7,.8,.9,1.,1.1,1.2]if not bias else [1.]):
            wall=d*.5-R-pos
            margin=np.minimum.reduce([wall,rotor,gates])
            for extra in [0.,.025,.05,.1]:
                reports.append(dict(bias_up_mm=bias,diameter_mm=d,extra_allowance_mm=extra,
                    port_risk=int((wall<=extra).sum()),rotor_risk=int((rotor<=extra).sum()),
                    fork_risk=int((gates<=extra).sum()),any_risk=int((margin<=extra).sum()),
                    min_port=wall.min()-extra,min_drum=rotor.min()-extra,min_fork=gates.min()-extra,
                    min_overall=margin.min()-extra))
    return data,reports
def tube(x,z,r):
    return cq.Solid.makeCylinder(r,44,(x,-22,z),(0,1,0))
def reopen(f):
    return {n.split('/')[-1]:(s.moved(loc),c) for s,n,loc,c in cq.Assembly.load(str(f))}
def revise(source,name,keys):
    original=reopen(source)
    tools=[tube(x,z,.50)for x,z in RAYS]
    a=cq.Assembly(name='clear_port_study')
    revised={}
    for tag,(obj,c)in original.items():
        if tag in keys:
            assert all(abs(obj.distance(tube(x,z,R))-.15)<1e-5 for x,z in RAYS)
            obj=obj.cut(*tools).clean()
            assert obj.Volume()<original[tag][0].Volume()
        assert obj.isValid()and len(obj.Solids())==1
        revised[tag]=obj
        a.add(obj,name=tag,color=c)
    out=HERE/f'{name}_{STAMP}.step'
    assert not out.exists()
    a.export(str(out))
    got={k:v[0]for k,v in reopen(out).items()}
    assert set(got)==set(revised)
    assert all(s.isValid() and abs(s.Volume()-revised[k].Volume())<1.e-4 for k,s in got.items())
    margins={}
    for tag,s in got.items():
        ds=[s.distance(tube(x,z,R))for x,z in RAYS]
        if tag in keys:
            assert np.allclose(ds,.35,atol=1.e-6),ds
            assert all(abs(s.intersect(t).Volume())<1e-5 for t in tools)
            margins[tag]=ds
        else:assert min(ds)>.1499,(tag,ds)
    assert len(margins)==2
    for u,v in itertools.combinations(got,2):
        if u in keys or v in keys:assert abs(got[u].intersect(got[v]).Volume())<1e-5,(u,v)
    return got,dict(beam_wall_gaps_mm=margins,removed_mm3={k:original[k][0].Volume()-got[k].Volume() for k in keys},
                    solids=len(got),step_roundtrip=True)

def section_check(carrier):
    # Probe the plate top and the lip opening on both sides of the housing.
    vals=[]
    for x,z in RAYS:
        for side,key in [(-1,'inlet'),(1,'downstream')]:
            obj=carrier[key]
            def inside(y,h):return obj.isInside((x,side*y,h),1.e-6)
            for y in [15.25,17.2,19.15]:
                assert not inside(y,z+.499)and inside(y,z+.501)
                assert not inside(y,z-.499)and inside(y,z-.501)
            for y in (12.69,13.8,15.1):
                assert not inside(y,22.6) and inside(y,z+.501)
                assert not inside(y,z+.499)
                if key=='inlet':assert inside(y,23.999)and not inside(y,24.001)
            vals.append(dict(plate=key,x=x,z=z,roof_min_mm=24.-z-.5 if key=='inlet'else None,
                lower_relief_y_span_mm=2.525,lower_mouth_width_mm=2*np.sqrt(.5**2-(22.60-z)**2),
                full_bore_y_span_mm=4.0))
    return vals
def write_csv(name,rows):
    with (HERE/f'{name}_{STAMP}.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def run():
    rows=read_trials()
    trial,summary=check(rows)
    print(crosscheck(rows),summary[0],summary[16],summary[-4])
    source=CAP/'retained_270101_1226'/'carrier_shifted_270101_1233.step'
    p,rec=revise(source,'carrier_1mm',('inlet','downstream'))
    inp=CAP/'inlet_fit_270101_1306'/'inlet_reference_270101_1312.step'
    both,summary2=revise(inp,'platform_1mm',('front','rear'))
    for y in (-21.66,-20.0,-19.25,-15.4,-13.0):
        assert not both['front'].isInside((0,y,23.149),1.e-6) and both['front'].isInside((0,y,23.151),1.e-6)
    sections=section_check(p)
    write_csv('trial',trial);write_csv('bounds',summary)
    record=dict(rows=len(rows),calibration_match=crosscheck(rows),rays_xz_mm=RAYS,
        maximum_transverse_mm=max(row['offset_mm']for row in trial),
        minimum_interport_web_mm=np.hypot(3.5,.30)-1.,outer_guide_spacing_mm=4.875-3.5-.50,
        port_radius_mm=.5,spot_radius_mm=R,axis_offset_mm=SHIFT,plate_checks=sections,
        carrier=rec,platform=summary2,remaining=[row for row in trial if not row['free_at_1mm']])
    with (HERE/f'geometry_{STAMP}.json').open('x')as f:json.dump(record,f,indent=2)
    print(record)
if __name__=='__main__':run()

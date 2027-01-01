"""Compare original fork hardware with raised optical plates and flat-fork platform."""
from pathlib import Path
import numpy as np
import json,cadquery as cq
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)
D=Path(__file__).resolve().parent
P=D.parent/'port_fit_270101_1314';S=D.parent/'double_stop_270101_1503'
def read(path):return {n.split('/')[-1]:s.moved(loc)for s,n,loc,col in cq.Assembly.load(str(path))}
def along(x,z,r,a,b):return cq.Solid.makeCylinder(r,b-a,(x,a,z),(0,1,0))
def gap(obj,parts):return min((obj.distance(p),k)for k,p in parts.items())
def block(lo,hi):return cq.Solid.makeBox(*(hi-lo),tuple(lo))
def fork(side):
    points=[(side*x,-12.,z)for x,z in [(1.65,22.85),(1.65,23.30),(3.85,24.85),(32.6,24.85),(32.6,22.85)]]
    poly=cq.Wire.makePolygon(points,close=True)
    body=cq.Solid.extrudeLinear(poly,[],(0,24.,0))
    assert body.isValid()
    return body
geo=np.load(D/'solids_270101_1533.npz')
plate=read(P/'carrier_1mm_270101_1317.step')
platform=read(P/'platform_1mm_270101_1317.step')
drum=read(S/'assembly_saddle177_270101_1511.step')
raw=json.loads((D.parents[1]/'flow/hardware_261231_1614.json').read_text())['stock_fork']
guide={}
for j,r in enumerate(raw):
    v=np.asarray(r['vertices']);a=v.min(axis=0);b=v.max(axis=0)
    if len(v)==8 and abs(abs(v[:,0]).min()-4.875)<.0001 and (abs(b[2]-22.6)<.001 or abs(a[2]-25.1)<.001):
        guide[str(j)]=block(a,b)
assert len(guide)>=4
c={**plate,**guide,**drum}
data={}
for side,name,g in ((-1,'left',157),(1,'right',158)):
    jaw=fork(side)
    assert all(min(np.linalg.norm(v-np.array(p.toTuple()))for p in jaw.Vertices())<5e-6 for v in geo['3.4_'+str(g)])
    scan=block(np.array([min(side*36,side*1.65),-12.,22.85]),np.array([max(side*36,side*1.65),12.,24.85]))
    guides=[along(side*32.65,23.85,.6,*a)for a in [(13.5,18.5),(-18.5,-13.5)]]
    shaft=along(side*32.65,23.85,.15,-13.5,13.5)
    guide_gap=min(gap(p,{**c,'sliding':scan})for p in guides)
    result=dict(shaft_gap_excluding_target=gap(shaft,c),guide_keepout_gap=guide_gap,
             full_swept_clearance=gap(scan,c),end_plate_clearance=gap(scan,plate),guide_surface_gap=gap(scan,guide),
             saddle_reference_gap=gap(scan,drum),flat_platform_overlap_mm3=jaw.intersect(platform[name+'_wall']).Volume(),
             base_margin_mm=25.1-24.85,overshoot_0_1_clearance=gap(jaw.translate((-.10*side,0,0)),c))
    assert result['flat_platform_overlap_mm3']>0 and result['full_swept_clearance'][0]>.24999
    assert guide_gap[0]>1.
    data[name]=result
for tag,x,z in [('middle',0.,22.65),('left_ray',-3.5,22.35),('right_ray',3.5,22.35)]:
    beam=along(x,z,.15,-20,20)
    data[tag]=dict(plate=gap(beam,plate),guide=gap(beam,guide),saddle=gap(beam,drum),
                margin_to_rotor_sweep=float(np.hypot(x,z)-22-.15),nominal_runout=float(np.hypot(x,z)-22-.15-.295))
    assert data[tag]['plate'][0]>.34999
with open(D/'fit_270101_1535.json','x')as out:json.dump(data,out,indent=2)
print(data)

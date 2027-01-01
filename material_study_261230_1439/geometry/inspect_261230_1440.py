"""Check the G140-L04 contacts against the prior geometry and save drawing inputs."""
from datetime import datetime
from pathlib import Path
import json, math
import numpy as np
import cadquery as cq

out=Path(__file__).resolve().parent
life=out.parents[1]
eng=out
src=out.parent/'input'/'benchmark_261230_1110.json'
cad=eng/'channel_g140_l04_261230_0210.step'
dim=eng/'dimensions_g140_l04_261230_0208.json'
d=json.loads(src.read_text())
views=json.loads(dim.read_text())
summary={}
for size,c in views.items():
    cfg=c['config']
    geoms=d['geometries']['G140-L04'][size]
    roles={g['id']:g['role'] for g in geoms['static']+geoms['rotor']}
    assert len(roles)==130 and roles[58]=='lip_bridge' and roles[55]=='throat_end'
    assert roles[59]=='approach' and roles[62]=='exit' and all(roles[i]=='cover' for i in [65,66,67])
    assert roles[69]=='throat_left' and roles[95]=='throat_right' and roles[121]=='cradle'
    assert roles[129]=='end_disc_right'
    inp=d['configs']['G140-L04'][cfg['pill']]
    keys='lane lip_z grade seat toe_grade toe_len gap_z bank flat_half span flanks body_width diameter length right'.split()
    assert all(cfg[k]==inp[k] for k in keys)
    sections={s['id']:np.array(s['vertices']) for s in geoms['static']+geoms['rotor']}
    lip=-cfg['lane']/2
    assert abs(sections[62][:,1].max()-lip)<1e-5
    assert abs(np.ptp(sections[62][:,1])-9)<1e-5
    assert abs(sections[62][:,2].max()-25.98)<1e-5
    assert abs(sections[121][:,2].max()-cfg['seat'])<1e-5
    assert abs(sections[69][:,0].max()+cfg['right'][0][0])<1e-5
    assert abs(sections[67][:,2].min()-cfg['lip_z']-cfg['gap_z'])<1e-5
    assert abs(sections[124][:,2].max()-c['dimensions']['mouth_z'])<1e-5
    summary[size]={k:cfg[k] for k in keys}
    summary[size].update(c['dimensions'])
    summary[size]['rear']=round(sections[59][:,1].min(),4)
    summary[size]['roof_path']=cfg['roof_path']
solids=cq.importers.importStep(str(cad)).solids().vals()
assert len(solids)==5 and all(s.isValid() for s in solids)
bounds=[]
for s in solids:
    b=s.BoundingBox()
    bounds.append([round(x,6) for x in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)])
a=summary['H24']
assert np.allclose(bounds[0][2:4],[a['rear'],-a['lane']/2])
assert np.allclose(bounds[1][2:5],[-40,-a['lane']/2,a['lip_z']+a['gap_z']])
assert bounds[2]==[-22,22,-14.8,14.8,-22,22]
assert np.allclose(bounds[3][4:],[a['seat'],a['seat']+a['diameter']])
summary.update(sources=[p.name for p in (src,cad,dim)],step_bounds_mm=bounds,ids=roles)
target=out/datetime.now().strftime('section_inputs_%y%m%d_%H%M.json')
with target.open('x') as f:json.dump(summary,f,indent=2)
print(target)

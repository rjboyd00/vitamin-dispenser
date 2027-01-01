"""Whole-stroke sight-line check, in mm. Read back both carrier STEP variants."""
from sightlines_270101_1231 import stock,beam,PORTS
from shifted_270101_1233 import PORTS as SHIFTED
from capture_270101_1228 import *
import csv

raw=json.loads((ROOT/'flow/hardware_261231_1614.json').read_text())['stock_fork']
jaws=[]
for g in raw:
    if g['move']not in [5,6]:continue
    p=np.array(g['vertices'])
    dx=3.4 if g['move']==5 else -3.4
    jaws.append(hull(np.vstack((p,p+[dx,0.,0.]))))
assert len(jaws)==2
py=ROOT.parent/'drum_trials_261229_1637/.venv/bin/python'
scene=json.loads(subprocess.check_output([py,'-B',SPACERS/'throat_block_270101_1213.py','--fixture']))
for k,i in zip([17,18,19,20,77,78],[55,56,57,58,68,94],strict=True):
    a=np.array(scene[k][1]);b=np.array(next(q for q in raw if q['id']==i)['vertices'])
    assert np.allclose(a.min(0),b.min(0)) and np.allclose(a.max(0),b.max(0))
rows=[]
for name,points,path in [('baseline',PORTS,'carrier_relief_270101_1231.step'),('raised',SHIFTED,'carrier_shifted_270101_1233.step')]:
    solids=[s.moved(loc)for s,n,loc,col in cq.Assembly.load(str(HERE/path))]
    for x,z in points:
        optic=beam(x,z)
        fixed=min(optic.distance(obj)for obj in solids)
        jaw=min(optic.distance(obj)for obj in jaws)
        assert abs(fixed-.15)<1e-5 and jaw>.34
        for mount in [0,.05,.10,.15,.20]:
            # Offset in any transverse direction, applied at both ends of the beam.
            drum=np.hypot(x,z)-22.-.295-.15-mount
            port=fixed-mount
            gate=jaw-mount
            rows.append(dict(group=name,x=x,z=z,beam_radius=.15,center_offset=.295,alignment_error=mount,
                drum_mm=round(float(drum),6),port_mm=round(port,6),swept_fork_mm=round(gate,6),
                positive_margin=int(min(drum,port,gate)>1e-6)))
        print(name,x,z,'fork',jaw,'port',fixed)
assert len(rows)==30
with (HERE/'alignment_270101_1234.csv').open('x')as f:
    writer=csv.DictWriter(f,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)

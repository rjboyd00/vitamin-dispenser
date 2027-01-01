"""STEP inspection of the three sight lines, relieved frame, and separate vertical stop concept."""
import inlet_270101_1309 as f
from inlet_270101_1309 import *
f.STAMP='270101_1312'
f.SIGHTS=(*SIGHTS,-4.45)
def build():
    pieces=stock()
    faces=single(pieces[1].fuse(ramp()))
    cover=single(stockpart(67).cut(bore(),ramp()))
    gate=gate_solid()
    l,r=side(-1),side(1)
    L=single(stockpart(71).fuse(hull(parts(69)[0])))
    R=single(stockpart(97).fuse(hull(parts(95)[0])))
    hood=stopblock(*FAMILIES['triangle15'])[0]
    fixed=dict(front=faces,rear=pieces[0],left_wall=l,right_wall=r,left_land=single(L.cut(faces)),right_land=single(R.cut(faces)),
               stop=gate,clear_cover=cover,hood=hood)
    parts3d=dict(**fixed,left_fork=jaw(-1,'flat',3.4),right_fork=jaw(1,'flat',3.4))
    gaps=nominal_fit(parts3d)
    assert min(a.distance(ray(-4.45))for a in parts3d.values())>.14999
    assert min(a.distance(gate_solid(9.65,True))for k,a in parts3d.items()if k!='stop')>.24999
    for key in ('left_wall','right_wall','clear_cover'):
        write(key,parts3d[key])
    shade=dict(left_wall='91A6AC',right_wall='91A6AC',left_land='6F828B',right_land='6F828B',
               clear_cover='ADBABE',hood='E5963E',left_fork='8D58AA',right_fork='8D58AA',stop='208C80')
    output=HERE/'inlet_reference_270101_1312.step'
    assert not output.exists()
    ass=cq.Assembly(name='inlet')
    for k,s in parts3d.items():ass.add(s,name=k,color=cq.Color(*[a/255 for a in bytes.fromhex(shade.get(k,'738995'))]))
    ass.export(str(output))
    got={n.split('/')[-1]:s.moved(loc)for s,n,loc,c in cq.Assembly.load(str(output))}
    assert set(parts3d)==set(got)
    assert all(got[k].isValid()and abs(got[k].Volume()-parts3d[k].Volume())<1.e-4 for k in got)
    nominal_fit(got)
    with (HERE/'assembly_fit_270101_1312.json').open('x')as out:
        json.dump(dict(ports=f.SIGHTS,clearances=gaps,step_roundtrip=True),out,indent=2)
if __name__=='__main__':build()

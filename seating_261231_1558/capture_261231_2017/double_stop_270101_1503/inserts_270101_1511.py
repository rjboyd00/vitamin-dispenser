"""Unmodified Ø44 retained rotor and outer interfaces. Export the V saddle and flat matched controls."""
from pathlib import Path
import json,sys,math
import numpy as np
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'retained_270101_1226'))
from oval_270101_1238 import cap,specimen,TOP,EDGE,HALF,DIMS
stamp='270101_1511'
a,b=-12.20,3.105
def material_level(x,z,rise):
    return z+rise*max(0.,abs(x)-1.5)/(HALF-1.5)
def check_mesh(p,z,rise):
    # Read back the printable triangles and check the top of the insert along vertical cuts.
    tri=np.array(cap.trimesh.load(str(p)).triangles)
    origin=tri[:,0]
    m=np.swapaxes((tri[:,1:]-origin[:,None])[:,:,:2],1,2)
    good=abs(np.linalg.det(m))>1e-7
    err=[]
    for y in [a+.09,(a+b)*.5,b-.09]:
        for x in [-4.5,-3.401,-3.38,-3.2,-2.7,-1.501,-1.49,-.8,0,.8,1.49,1.501,2.7,3.2,3.38,3.401,4.5]:
            coords=np.linalg.solve(m[good],(np.array([x,y])-origin[good,:2])[...,None])[...,0]
            hits=(coords.min(1)>=-1.e-9)&(coords.sum(1)<=1.+1.e-9)
            surface=(origin[good,2]+np.sum(coords*(tri[good,1:,2]-origin[good,2,None]),axis=1))[hits].max()
            target=material_level(x,z,rise) if abs(x)<HALF else TOP
            err.append(abs(surface-target))
    assert max(err)<1e-5
    return dict(samples=len(err),max_deviation_mm=max(err))
def make_candidate(old,row,z,rise):
    key=('saddle'if rise else 'flat')+str(round(z*10))
    init=old['insert']
    # New material only inside the original straight rib cavity, with no cantilevered thin tip.
    section=[(-HALF,row.floor),(HALF,row.floor),(HALF,z+rise)]
    if rise:section.extend([(1.5,z),(-1.5,z)])
    section.append((-HALF,z+rise))
    add=cap.profile(section,a,b)
    part=cap.single(init.fuse(add))
    assert abs(part.Volume()-init.Volume()-(b-a)*(2*HALF*(z-row.floor)+(HALF-1.50)*rise))<1e-5
    assert init.cut(part).Volume()<1e-5
    group=dict(old,insert=part)
    fit=cap.nominal_fit(group)
    assert abs(fit['insert_bolt']-.10)<1e-5
    assert abs(max(math.hypot(v.X,v.Z)for v in part.Vertices())-21.80)<1.e-6
    lift=part.translate((0,0,.21)).intersect(old['bolt'].translate((0,0,.10))).Volume()
    assert lift>.0001
    metrics=cap.print_part(key,part)
    audit=check_mesh(out/f'{key}_{stamp}.stl',z,rise)
    cap.assembly('assembly_'+key,group)
    return dict(name=key,shelf_mm=z,ramp_rise_mm=rise,added_profile=section,lift_interference=lift,
           verified_gaps_mm=fit,mesh=metrics,section=audit)
def main():
    cap.HERE=out;cap.STAMP=stamp
    common,row,block=specimen()
    assert np.allclose([HALF,TOP,row.face,row.floor],[3.385,21.28,b,16.10346053554])
    solid=cap.single(common['insert'].fuse(cap.box([-HALF,HALF],[a,b],[row.floor,21.28])))
    tests={'tool_access':cap.drill_access(common['rotor'],solid,common['shaft'])}
    tests['variants']=[make_candidate(common,row,z,h) for z in (17.3,17.7)for h in (0.,.65)]
    with (out/f'geometry_{stamp}.json').open('x')as f:json.dump(tests,f,indent=2)
    print([(s['name'],s['section'],s['mesh']['watertight'])for s in tests['variants']])
if __name__=='__main__':main()

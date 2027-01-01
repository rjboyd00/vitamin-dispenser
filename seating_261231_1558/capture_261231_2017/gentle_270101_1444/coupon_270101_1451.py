"""Freestanding bench coupon holder. No part of this jig goes in the pill path."""
from pathlib import Path
import cadquery as cq
import numpy as np, trimesh, csv, math, zipfile
root=Path(__file__).resolve().parent
stamp='270101_1451'
def part(name,ext):return root/f'{name}_{stamp}.{ext}'
def block(x,y,h,z=0.):
    return cq.Workplane('XY',origin=(0,0,z)).box(x,y,h,centered=(True,True,False))
def holes(plate):
    return (plate.faces('>Z').workplane().pushPoints([(x,y)for x in (-35,35)for y in (-18,18)])
            .hole(3.6))
base=holes(block(82,52,5.4).edges('|Z').fillet(3)).cut(block(60.6,40.6,4,3.))
frame=holes(block(82,52,2.4).edges('|Z').fillet(3)).cut(block(54,34,3))
frame=frame.faces('>Z').edges().chamfer(.35)
pieces=dict(tray=base,retainer=frame,plain=block(60,40,2.4),backing=block(60,40,2.2))
shims=block(60,40,.2)
def assembly(name,back,cover):
    group=cq.Assembly(name=name)
    members=[('tray',base,0.),('insert',back,3.),('retainer',frame,5.4)]
    if cover:members.append(('cut_sheet',shims,5.2))
    objects=[]
    for label,part_object,z in members:
        obj=part_object.translate((0,0,z))
        for other in objects:assert obj.intersect(other).val().Volume()<1.e-6
        objects.append(obj)
        group.add(obj,name=label,color=cq.Color({'tray':'slategray','retainer':'lightsteelblue','insert':'orange','cut_sheet':'teal'}[label]))
    assert math.isclose(objects[-1 if cover else 1].val().BoundingBox().zmax,5.4)
    path=part(name,'step')
    assert not path.exists()
    group.export(str(path))
    solids=cq.importers.importStep(str(path)).solids().vals()
    assert len(solids)==len(objects) and all(s.isValid() for s in solids)
checks=[]
for name,wp in pieces.items():
    solid=wp.val()
    assert solid.isValid() and len(wp.solids().vals())==1
    assert not part(name,'stl').exists()
    cq.exporters.export(solid,str(part(name,'stl')),tolerance=.015,angularTolerance=.06)
    mesh=trimesh.load_mesh(part(name,'stl'))
    assert mesh.is_volume and mesh.is_watertight and len(mesh.split())==1 and abs(mesh.volume/solid.Volume()-1)<.001
    checks.append(dict(part=name,x=mesh.extents[0],y=mesh.extents[1],z=mesh.extents[2],solid_mm3=solid.Volume(),mesh_mm3=mesh.volume,triangles=len(mesh.faces)))
assembly('bare_fixture',pieces['plain'],False)
assembly('faced_fixture',pieces['backing'],True)
with part('solid_audit','csv').open('x')as f:
    w=csv.DictWriter(f,fieldnames=checks[0]);w.writeheader();w.writerows(checks)
print(checks)

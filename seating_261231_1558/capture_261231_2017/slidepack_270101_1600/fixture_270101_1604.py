"""Unpowered stationary pocket coupon. Local millimetre axes are those of the registered 17.70 mm V."""
from pathlib import Path
from dataclasses import dataclass
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_Options
import json,math,numpy as np,trimesh

BOPAlgo_Options.SetParallelMode_s(False)
ROOT=Path(__file__).resolve().parent
TAG='270101_1604'
def box(x,y,z):
    return cq.Solid.makeBox(x[1]-x[0],y[1]-y[0],z[1]-z[0],(x[0],y[0],z[0]))
def section(points,lo,hi):
    return cq.Workplane('XZ',origin=(0,hi,0)).polyline(points).close().extrude(hi-lo).val()
def join(*solids):
    s=solids[0].fuse(*solids[1:]).clean()
    assert len(s.Solids())==1 and s.isValid() and s.Volume()>0
    return s.Solids()[0]
def symmetric(a,b,k):
    return sorted((k*a,k*b))
def bounds(shape):
    b=shape.BoundingBox()
    return np.array([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])
def interference(x,y):
    return x.intersect(y).Volume()
@dataclass(frozen=True)
class Coupon:
    front:float=-12.20
    stop:float=3.105
    back:float=19.2
    tail:float=20.7
    travel:float=16.355
    def floor(self,sweep=False,handle=False):
        b=self.travel if sweep else 0
        lower=section([(-3.15,12.95),(3.15,12.95),(4.58,14.4),(4.58,17.7),(-4.58,17.7),(-4.58,14.4)],self.front,self.tail+b)
        ridges=[section([(s*1.50,17.7),(s*3.385,17.7),(s*3.385,18.35)],self.front,self.stop+b) for s in (-1,1)]
        grip=[box((-6.80,6.80),(self.back,26.0+b),(12.95,20.60))] if handle else []
        return join(lower,*ridges,*grip)
    def frame(self):
        cap=cq.Solid.makeCylinder(22,2.425,(0,-14.8,0),(0,1,0))
        cap=cap.intersect(box((-7,7),(-14.8,-12.375),(10,22.5)))
        pieces=[cap,box((-7,7),(self.stop,self.back),(10,12.95))]
        for s in (-1,1):
            pieces.extend([box(symmetric(6.,7.,s),(-12.375,self.stop),(10,12.95)),
                           box(symmetric(4.9,7.,s),(self.stop,self.back),(12.95,18.7))])
        return join(*pieces)
    def lid(self):
        top=[(-4.58,18.7),(4.58,18.7),(4.58,21.28),(2.,21.70),(0.,21.80),(-2.,21.70),(-4.58,21.28)]
        parts=[section(top,self.stop,self.back),box((-7,7),(self.stop,self.back),(18.7,20.7))]
        parts.extend(box(symmetric(3.385,4.58,s),(self.front,self.stop),(18.7,21.28))for s in (-1,1))
        return join(*parts)
    def wall(self,height):
        return box((-31,31),(15.2,19.2),(-31,52)).cut(box((-7.35,7.35),(15.1,19.3),(9.65,height)))
    def check(self):
        frame=self.frame();lid=self.lid();plate=self.floor()
        full=self.floor(sweep=True)
        allparts=[frame,lid,full,self.floor(sweep=True,handle=True)]
        for i,j in [(0,1),(0,2),(0,3),(1,2),(1,3)]:
            assert interference(allparts[i],allparts[j])<1e-7
        old=self.wall(21.65);new=self.wall(22.15)
        for s in allparts:
            assert interference(s,new)<1.e-7 and s.distance(new)>.34999
        path=box((-3.385,3.385),(-12.375,self.stop),(-32.,21.28))
        opened=plate.translate((0,self.travel,0))
        for s in [frame,lid,opened]:
            assert interference(s,path)<1e-7
        stats={'lid_to_swept_plate_mm':lid.distance(full),
               'lid_to_old_window_overlap_mm3':interference(lid,old),
               'frame_to_new_window_mm':frame.distance(new),
               'lid_to_new_window_mm':lid.distance(new),
               'nose_to_endcap_mm':self.front+12.375,
               'plate_overrun_mm':bounds(opened)[0,1]-self.stop,
               'remaining_support_mm':self.back-bounds(opened)[0,1],
               'span_side_mm':(4.9-4.58),
               'max_linearized_tip_offset_mm':.32+.64*(self.stop-self.front)/(self.back-self.stop),
               'pitch_allowance_deg_about_guide_mid':math.degrees(math.atan2(.35,(self.stop+self.back)/2-self.front))}
        assert stats['lid_to_old_window_overlap_mm3']>0
        assert abs(stats['lid_to_swept_plate_mm']-.35)<1e-6
        return stats
def save(name,s,expected=1):
    path=ROOT/f'{name}_{TAG}.step'
    assert not path.exists()
    cq.exporters.export(s,str(path))
    check=cq.importers.importStep(str(path)).val()
    assert check.isValid() and len(check.Solids())==expected
    assert abs(check.Volume()-s.Volume())<1.e-5
    if expected>1:return
    stl=path.with_suffix('.stl')
    assert not stl.exists()
    base=bounds(s)[0][2]
    s.translate((0,0,-base)).exportStl(str(stl),tolerance=.002,angularTolerance=.02)
    mesh=trimesh.load(stl)
    assert mesh.is_volume and mesh.body_count==1
    assert np.max(np.abs(mesh.extents-np.diff(bounds(s),axis=0)))<.002
    assert abs(mesh.volume-s.Volume())<.1
    return {'volume_mm3':s.Volume(),'bounds_mm':bounds(s).tolist(),'mesh_triangles':len(mesh.faces)}
def main():
    rig=Coupon();result=rig.check()
    parts={'base':rig.frame(),'stop':rig.lid(),'plate':rig.floor(),'pull':rig.floor(handle=True)}
    result['parts']={name:save(name,s)for name,s in parts.items()}
    for name,offset in [('closed',0.),('open',rig.travel)]:
        assembly=cq.Compound.makeCompound([parts['base'],parts['stop'],parts['plate'].translate((0,offset,0))])
        save(name,assembly,3)
    with (ROOT/f'fit_{TAG}.json').open('x')as f:json.dump(result,f,indent=2)
    print('Nominal assembly and swept check passed')
if __name__=='__main__':main()

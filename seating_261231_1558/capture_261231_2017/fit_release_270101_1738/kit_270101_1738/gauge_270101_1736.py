"""Stationary 7311 pocket pair, dimensions in mm. Both test pockets share the backing plate."""
from pathlib import Path
import math,json
import cadquery as cq
import numpy as np
import trimesh
D=Path(__file__).resolve().parent
half=7.177234000388531
class Block:
    @staticmethod
    def layer(w,d,h,x,y,z):
        return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,False,False))
    @staticmethod
    def disc(r,h,z):
        return cq.Workplane('XY',origin=(0,0,z)).circle(r).extrude(h)
    def cell(self,x,depth,mark):
        crop=self.layer(23,19,12,0,27,0)
        wall=crop.cut(self.disc(42,13,-.5)).intersect(self.layer(23,19,9,0,27,0))
        reach=48*math.tan(math.radians(half))
        cut=cq.Workplane('XY',origin=(0,0,-.5)).polyline([(0,0),(-reach,48),(reach,48)]).close().extrude(4)
        notch=cut.cut(self.disc(42-depth,5,-1))
        rotor=crop.intersect(self.disc(41.6,3,0)).cut(notch)
        for j in range(mark):
            marker=cq.Workplane('XY',origin=(-8+4*j,29.5,2.3)).circle(1.13).extrude(1)
            rotor=rotor.cut(marker)
        return [obj.translate((x,-27,2))for obj in (wall,rotor)]
    def make(self):
        plate=self.layer(46,19,2,23,0,0)
        for x,depth,mark in ((11.5,8.76329362868057,1),(34.5,8.,2)):
            for part in self.cell(x,depth,mark):plate=plate.union(part)
        assert len(plate.solids().vals())==1 and plate.val().isValid()
        return plate

def check(path,expected):
    m=trimesh.load_mesh(path,process=True)
    assert m.is_volume and m.is_watertight and len(m.split())==1
    assert np.allclose(m.extents,expected,atol=.025) and abs(m.bounds[0,2])<.001
    return dict(extents_mm=m.extents.tolist(),volume_mm3=float(m.volume),triangles=len(m.faces))
if __name__=='__main__':
    plate=Block().make()
    b=D/'gauge_270101_1736.stl';s=D/'gauge_270101_1736.step';p=D/'replica_print_two_270101_1736.stl'
    for q in (b,s,p):assert not q.exists()
    cq.exporters.export(plate,str(s));cq.exporters.export(plate,str(b),tolerance=.008,angularTolerance=.05)
    re=cq.importers.importStep(str(s))
    assert len(re.solids().vals())==1 and re.val().isValid() and abs(re.val().Volume()-plate.val().Volume())<.001
    body=re.val()
    for x,width in [(11.5,8.76329362868057),(34.5,8.)]:
        def inside(dx,r,h):return body.isInside((x+dx,r-27,2+h),.00005)
        assert inside(0,42-width-.01,1) and not inside(0,42-width+.01,1)
        assert inside(0,42+.01,7) and not inside(0,42-.01,7)
        side=38*math.tan(math.radians(half))
        assert inside(side+.01,38,1) and not inside(side-.01,38,1)
        assert inside(-side-.01,38,1) and not inside(-side+.01,38,1)
        assert inside(0,38,-.1) and not inside(0,38,.1)
    v=np.loadtxt(D/'vertices_270101_1735.csv',delimiter=',',skiprows=1)
    v[:,2]-=v[:,2].min()
    # Approximate one curved face by a flat landing with a sloped perimeter for bed contact.
    rim=(v[:,2]>.01)&(v[:,2]<.1)
    assert rim.sum()==20
    v[rim,:2]*=2.95/np.linalg.norm(v[rim,:2],axis=1)[:,None]
    v[rim,2]=0.
    replica=trimesh.convex.convex_hull(v)
    replica.export(p)
    report=dict(gauge=check(b,[46,19,11]),replica=check(p,[7.4,7.4,4.1]),z_mm=3.,root_mm=[33.23670637131943,34.],half_deg=half)
    assert abs(report['gauge']['volume_mm3']/body.Volume()-1)<.002
    with (D/'verification_270101_1736.json').open('x')as f:json.dump(report,f,indent=2)
    print(report)


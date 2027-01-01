"""Removable neck, shoulder closure, reservoir, and gravity lid for the 5.10 mm test fixture."""
from datetime import datetime
from pathlib import Path
from math import pi, sqrt, asin
import json
import cadquery as cq
import trimesh

ROOT = Path(__file__).parent.resolve()
FIXTURE = ROOT/'round_fit_261229_2317'/'smaller_drum_510_261229_2317.step'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cylinder(radius, lo, hi):
    return cq.Solid.makeCylinder(radius, hi-lo, (0,0,lo))


def block(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1-x0, y1-y0, z1-z0, (x0,y0,z0))


def single(body):
    require(body.isValid() and len(body.Solids())==1,'Expected one valid solid')
    return body.Solids()[0]


def load(path):
    return {name.split('/')[-1]:(s.moved(loc),col)
            for s,name,loc,col in cq.Assembly.load(str(path))}


class FillCup:
    def __init__(self):
        # The original Y strips extend 3 mm inward from |Y| = 14.9.
        # The two additional shoulder ledges span |X| = 14 through 31.
        opening = cylinder(14,51,57).intersect(block(-17,17,-11.9,11.9,51,57))
        plate = block(-31,31,-17.9,17.9,52,56).cut(opening)
        path = [(14,56),(14,74),(20,80),(20,108),(22,108),(22,80),(16,74),(16,56)]
        wall = cq.Workplane('XZ').polyline(path).close().revolve(360,(0,0),(0,1)).val()
        self.cup = single(plate.fuse(wall).clean())
        self.lid = single(cylinder(24.3,104,112).cut(cylinder(22.3,103,108)).clean())
        source=FIXTURE if FIXTURE.exists() else ROOT/'round_with_cup_261229_2319.step'
        self.base = {k:v for k,v in load(source).items() if k not in ('cup','lid')}
        require(len(self.base)==14 and 'edge_far5' in self.base,'Unexpected base assembly')
        self.parts = {'cup':(self.cup,cq.Color(.21,.57,.69)), 'lid':(self.lid,cq.Color(.08,.26,.36))}
        self.metrics = {}

    def verify(self):
        for name,(part,_) in self.base.items():
            require(part.BoundingBox().zmax<52.00001,name)
            if name in ('front','rear','left','right'):
                require(self.cup.distance(part)<1e-6 and self.cup.intersect(part).Volume()<1e-5,
                        'Seat contact '+name)
        require(self.lid.distance(self.cup)<1e-6 and self.lid.intersect(self.cup).Volume()<1.e-6,'Lid fit')
        skirt = cylinder(24.3,104,107.9).cut(cylinder(22.3,103,108))
        require(abs(skirt.distance(self.cup)-.30)<1.e-6,'Lid skirt clearance')
        # Every original + new rectangular ledge must be contained in the cup.
        for lo,hi in [(-31,-14),(14,31)]:
            require(block(lo,hi,-15.2,15.2,52,56).cut(self.cup).Volume()<1.e-5,'X ledge')
        for lo,hi in [(-17.9,-11.9),(11.9,17.9)]:
            require(block(-20,20,lo,hi,52,56).cut(self.cup).Volume()<1.e-5,'Y ledge')
        # Check the entire joint over the asymmetric throat at Z = 52.
        gap = block(-21.5,15,-15.2,15.2,52,56).cut(self.cup)
        require(len(gap.Solids())==1,'Unexpected second opening')
        area = 2*(11.9*sqrt(14**2-11.9**2)+14**2*asin(11.9/14))
        require(abs(gap.Volume()/4-area)<1.e-5,'Unexpected aperture area')
        require(gap.cut(cylinder(14,51,57)).Volume()<1.e-5,'Uncovered corner')
        for z,r in [(60,14),(73.8,14),(77,17),(80.1,20),(106,20)]:
            for sign in (-1,1):
                require(self.cup.isInside((sign*(r+.01),0,z)) and
                        not self.cup.isInside((sign*(r-.01),0,z)),'Internal profile')
        self.metrics.update(single_joint_opening_mm2=round(area,5),rim_to_lid_radial_mm=.30,
                neck_inner_diameter_mm=28,opening_y_mm=23.8,shoulder_X_and_Y_coverage=True,
                seat_z_mm=52,ceiling_z_mm=108,base_bodies=14)

    def save(self):
        self.verify()
        stamp=datetime.now().strftime('%y%m%d_%H%M')
        out=ROOT/f'fill_cup_{stamp}'
        out.mkdir()
        for key,(body,_) in self.parts.items():
            body.exportStep(str(out/f'{key}_{stamp}.step'))
            check=single(cq.importers.importStep(str(out/f'{key}_{stamp}.step')).val())
            require(abs(body.Volume()-check.Volume())<.0001,key+' STEP')
            oriented = body if key=='cup' else body.rotate((0,0,0),(1,0,0),180)
            bed=oriented.translate((0,0,-oriented.BoundingBox().zmin))
            path=out/f'{key}_{stamp}.stl'
            bed.exportStl(str(path),tolerance=.01,angularTolerance=.06,relative=False)
            m=trimesh.load_mesh(path)
            require(m.is_watertight and m.is_volume and m.body_count==1 and m.is_winding_consistent,key+' mesh')
            require(abs(m.volume/body.Volume()-1)<.002 and abs(m.bounds[0,2])<.0001,'STL placement or volume')
            self.metrics[key]=dict(mesh_dimensions_mm=m.extents.round(4).tolist(),watertight=True,solid_count=1)
        combined={**self.base,**self.parts}
        asm=cq.Assembly(name='Round_fit')
        for name,(body,col) in combined.items():
            asm.add(body,name=name,color=col)
        example=out/f'round_with_cup_{stamp}.step'
        asm.export(str(example))
        after=load(example)
        require(set(after)==set(combined),'Assembly names')
        for name,(body,_) in combined.items():
            recovered=single(after[name][0])
            require(abs(body.Volume()-recovered.Volume())<.002 and
                    (body.Center()-recovered.Center()).Length<.001,'Assembly reload '+name)
        self.metrics['reopened_assembly_solids']=len(after)
        (out/f'checks_{stamp}.json').write_text(json.dumps(self.metrics,indent=2))
        print(out,self.metrics,flush=True)

if __name__=='__main__':
    FillCup().save()

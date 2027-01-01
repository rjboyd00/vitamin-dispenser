"""Two level direct-chute inspection models. Millimeter coordinates, front at negative Y."""
import sys, os, json
for name in ('OMP_NUM_THREADS','NUMBA_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[name]='1'

from datetime import datetime
from itertools import combinations
from pathlib import Path
from math import sqrt, asin
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)

ROOT = Path(__file__).resolve().parent
R, HALF, PLANE, END = 22., 14.8, 15.2, 19.2
TIES = [(s*27.,z) for s in (-1,1) for z in (-15.,37.)]
LOCATORS = [(x,z) for x in (-27.,27.) for z in (-8.,8.)]
PIN, SOCKET, RECEPTOR = 1.50, 1.52, 1.55
PIN_DEPTH, PIN_EXPOSED = 8.50, 3.50
SHAFT, FLAT, KEY_GAP = 5.50, 4.20, .15
JOURNAL, BEARING = 4., 4.10
TEAL, BONE, NIGHT, GOLD, CORAL = '0A9285','D9E5E6','21536A','F4AC36','F46A45'


def verify(test, detail):
    if not test:
        raise ValueError(detail)


def rod(radius, a, b, x=0., z=0.):
    return cq.Solid.makeCylinder(radius,b-a,(x,a,z),(0,1,0))


def profile(points, a, b):
    return cq.Workplane('XZ',origin=(0,b,0)).polyline([tuple(p) for p in points]).close().extrude(b-a).val()


def dshaft(a,b,gap=0.):
    trim = cq.Solid.makeBox(16,b-a+2,6,(-8,a-1,FLAT+gap))
    return rod(SHAFT+gap,a,b).cut(trim).clean()


def one(s,label):
    verify(s.isValid() and len(s.Solids())==1 and s.Volume()>0,label)
    return s.Solids()[0]


def clear(a,b,minimum,label):
    d = a.distance(b)
    verify(d>=minimum-1e-5, f'{label} gap only {d} mm')
    return round(d,5)


def check_pairs(parts):
    for k,j in combinations(parts,2):
        a,b = parts[k],parts[j]
        if a.distance(b)<1e-6:
            v = a.intersect(b).Volume()
            verify(v<1e-5,f'{k} and {j} intersect by {v} cubic mm')


# Axial span, floor width, center depth, final inlet gap.
DIMS={'U028':(4.5,9.3,8.75,5.1), 'U051':(5.55,10.2,9.65,6.1)}

class Fixture:
    def __init__(self,code):
        span,width,depth,gap=DIMS[code]
        self.base=dict(left=[(-8.2,0),(-8.2,23),(-17,52)],right=[(5.7,0),(5.7,26),(15,52)])
        loop=self.base['left']+list(reversed(self.base['right']))
        # Trim XZ edges by 0.25 mm for removable covers.
        self.passage=one(cq.Workplane('XZ',origin=(0,17,0)).polyline(loop).close().offset2D(-.25,kind='arc').extrude(34).val(),'guide relief')
        self.shared = dict(left=self.wall('left',-1),right=self.wall('right',1),
                           rear=self.plate(1),front=self.plate(-1),shaft=self.drive())
        self.pins = {f'pin_{end}_{i}':rod(PIN,*sorted((s*(PLANE-PIN_DEPTH),s*(PLANE+PIN_EXPOSED))),x,z)
                     for end,s in [('front',-1),('rear',1)] for i,(x,z) in enumerate(LOCATORS)}
        self.colors = dict(left=BONE,right=BONE,rear=NIGHT,front=NIGHT,shaft=GOLD)
        self.rot=self.rotor(dict(span=span,r=width/2,seat=22-depth,flare_z=min(20.05,22-depth*.38),flare=.85))
        self.guides=self.guide_pair(dict(lane=gap))

    def wall(self,k,side):
        # Both sides of the 14 mm outlet continue up to the exact circular bore.
        pts = self.base[k] + [(side*30,52),(side*32,50),(side*32,-29),(side*30,-31),
                              (side*7,-31),(side*7,-10),(self.base[k][0][0],-10)]
        wall = profile(pts,-PLANE,PLANE).cut(rod(22.5,-16,16))
        for x,z in TIES:
            if x*side>0:
                for a,b in [(-16,-4.7),(4.7,16)]:
                    wall = wall.cut(rod(1.25,a,b,x,z))
        for x,z in LOCATORS:
            if x*side>0:
                for a,b in [(-16,-6.2),(6.2,16)]:
                    wall=wall.cut(rod(SOCKET,a,b,x,z))
        return one(wall.clean(),k)

    @staticmethod
    def plate(side):
        a,b = sorted((side*PLANE,side*END))
        p = profile([(-32,-29),(-30,-31),(30,-31),(32,-29),(32,50),(30,52),(-30,52),(-32,50)],a,b)
        for x,z in TIES:
            p = p.cut(rod(1.8,a-1,b+1,x,z))
        for x,z in LOCATORS:
            p = p.cut(rod(RECEPTOR,a-1,b+1,x,z))
        return one(p.cut(rod(BEARING,a-1,b+1)), 'Plate')

    @staticmethod
    def drive():
        # The 30 mm D section remains captured between the two plates.
        shaft = dshaft(-15,15).fuse(rod(JOURNAL,-20.7,35))
        grip_flat = cq.Solid.makeBox(12,13,4,(-6,24,3))
        return one(shaft.cut(grip_flat).clean(),'Shaft')

    @staticmethod
    def rotor(c):
        r,f,z,h,b = c['r'], c['flare'],c['seat'],c['flare_z'],c['span']/2
        verify(0<b<HALF and FLAT+KEY_GAP < z < h < sqrt(R**2-r**2), 'Invalid pocket')
        cut = profile([(-r,z),(r,z),(r,h),(r+f,23),(-r-f,23),(-r,h)],-b,b)
        drum = rod(R,-HALF,HALF).cut(dshaft(-16,16,KEY_GAP)).cut(cut)
        # Two short blind bores take temporary pull screws on the removal face only.
        for x in (-13,13):
            drum = drum.cut(rod(1.25,-16,-8.8,x))
        return one(drum.clean(),'Drum')

    def guide_pair(self,c):
        k = c['lane']/2
        verify(0<k<PLANE,'Guide half gap')
        pair = {}
        for name,s in [('front_guide',-1),('rear_guide',1)]:
            v = [(s*k,22.6),(s*k,28),(s*PLANE,50),(s*PLANE,22.6)]
            prism = cq.Workplane('YZ',origin=(-24,0,0)).polyline(v).close().extrude(48).val()
            pair[name] = one(prism.intersect(self.passage).clean(),name)
        return pair

    @staticmethod
    def step(path,parts):
        asm = cq.Assembly(name='Hand_fixture')
        for name,(part,rgb) in parts.items():
            asm.add(part,name=name,color=cq.Color(*(x/255 for x in bytes.fromhex(rgb))))
        asm.export(str(path))
        rebuilt = cq.Assembly.load(str(path))
        bodies = {name.split('/')[-1]:s.moved(loc) for s,name,loc,color in rebuilt}
        verify(set(parts)==set(bodies),str(path))
        for k,(s,col) in parts.items():
            b = one(bodies[k],k)
            verify(abs(b.Volume()-s.Volume())<.002 and (b.Center()-s.Center()).Length<.001,'STEP reload '+k)
        return len(bodies)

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
    def __init__(self,base):
        # The original Y strips extend 3 mm inward from |Y| = 14.9.
        # The two additional shoulder ledges span |X| = 14 through 31.
        opening = cylinder(14,51,57).intersect(block(-17,17,-11.9,11.9,51,57))
        plate = block(-31,31,-17.9,17.9,52,56).cut(opening)
        path = [(14,56),(14,74),(20,80),(20,108),(22,108),(22,80),(16,74),(16,56)]
        wall = cq.Workplane('XZ').polyline(path).close().revolve(360,(0,0),(0,1)).val()
        self.cup = single(plate.fuse(wall).clean())
        self.lid = single(cylinder(24.3,104,112).cut(cylinder(22.3,103,108)).clean())
        self.base=base
        self.metrics={}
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
        gap = block(-17,15,-15.2,15.2,52,56).cut(self.cup)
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



def build(code,tag):
    span,width,depth,gap=DIMS[code]
    fixture=Fixture(code)
    base=fixture.shared.copy()
    values={}
    sweep=rod(22,-14.8,14.8)
    for k in ['left','right','front','rear']:
        values['drum_to_'+k+'_mm']=clear(sweep,base[k],.5 if k in ('left','right') else .40,k)
    for k in ['front','rear']:
        taper=fixture.guides[k+'_guide']
        values[k+'_guide_to_walls_mm']=min(clear(taper,base[side],.24999,side) for side in ['left','right'])
        values[k+'_guide_to_rotation_mm']=clear(taper,sweep,.59999,k)
        base[k]=one(base[k].fuse(taper).clean(),k)
    values['guide_gap_mm']=clear(base['front'],base['rear'],gap-.00001,'throat')
    verify(abs(values['guide_gap_mm']-gap)<.0001,'throat')
    values['shaft_gap_mm']=clear(fixture.rot,base['shaft'],.14999,'key')
    parts={k:(s,fixture.colors[k]) for k,s in base.items()}
    parts.update({k:(s,CORAL) for k,s in fixture.pins.items()})
    parts[code]=(fixture.rot,TEAL)
    cup=FillCup(parts)
    cup.verify()
    parts.update(cup=(cup.cup,'4FA1C3'),lid=(cup.lid,'175C81'))
    check_pairs({k:s for k,(s,_) in parts.items()})
    path=ROOT/f'direct_{code.lower()}_{tag}.step'
    verify(not path.exists(),'Use another minute stamp')
    values['reopened_solids']=fixture.step(path,parts)
    verify(values['reopened_solids']==16,'Solid count')
    actual=load(path)
    for k in ('front','rear'):
        sign=-1 if k=='front' else 1
        for z in (23,27.9,30,43,48):
            half=gap/2+max(0,z-28)*(15.2-gap/2)/22
            inside=actual[k][0].isInside
            verify(inside((0,sign*(half+.01),z)) and not inside((0,sign*(half-.01),z)),k+' taper')
    for k in ('left','right'):
        sign=-1 if k=='left' else 1
        (_,z0),(x1,z1),(x2,z2)=fixture.base[k]
        for z in (22.8,27,36,49):
            x=x1+(x2-x1)*max(0,z-z1)/(z2-z1)
            inside=actual[k][0].isInside
            verify(inside((x+sign*.01,0,z)) and not inside((x-sign*.01,0,z)),k+' slope')
    values.update(cup=cup.metrics,angle_deg=0,wall_profiles_xz_mm=fixture.base,taper_z_mm=[28,50],profile_probe_mm=.01)
    rotor=actual[code][0]
    floors=[f for f in rotor.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-(22-depth))<1e-5 and abs(f.normalAt().z-1)<1e-5]
    verify(len(floors)==1,'One centered floor')
    box=floors[0].BoundingBox()
    verify(abs(box.ylen-span)<1e-5 and abs(box.xlen-width)<1e-5 and abs(box.zlen)<1e-5,'Pocket dimensions')
    verify(abs(box.xmin+box.xmax)+abs(box.ymin+box.ymax)<1e-5,'Pocket alignment')
    values['pocket_mm']=dict(axial_span=round(box.ylen,4),width=round(box.xlen,4),depth=round(R-box.zmin,4))
    values['drum_volume_mm3']=round(rotor.Volume(),5)
    values['nominal_overhang_each_side_mm']=round((gap-span)/2,5)
    values['maximum_nominal_axial_shift_mm']=round(PLANE-HALF,5)
    print(path,values['pocket_mm'],values['guide_gap_mm'],flush=True)
    return values,actual

def main():
    if (ROOT.parent/'source'/'palette_261229_2333.py').is_file():
        sys.path.insert(0,str(ROOT.parent/'source'))
        from palette_261229_2333 import DRUMS
        for code,v in DIMS.items():verify(v==DRUMS[code],code+' dimensions differ from simulator')
    tag=datetime.now().strftime('%y%m%d_%H%M')
    logs={}
    shapes={}
    for code in DIMS:
        logs[code],shapes[code]=build(code,tag)
    a,b=shapes.values()
    same=sorted((a.keys() & b.keys())-{'front','rear'})
    verify(len(same)==13,'Shared body count')
    for k in same:
        first,second=a[k][0],b[k][0]
        verify(abs(first.Volume()-second.Volume())<1e-5 and (first.Center()-second.Center()).Length<1e-5,k+' changed between assemblies')
    logs['shared_bodies']=same
    p=ROOT/f'pair_checks_{tag}.json'
    with p.open('x') as f:json.dump(logs,f,indent=2)
    print(p,flush=True)

if __name__=='__main__':main()

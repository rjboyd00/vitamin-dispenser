"""Straight-track, beveled cradle and BE1 inspection gauge. Millimeter coordinates, front at negative Y."""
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
    overlaps=[]
    for k,j in combinations(parts,2):
        a,b = parts[k],parts[j]
        if a.distance(b)<1e-6:
            v = a.intersect(b).Volume()
            overlaps.append(v)
            verify(v<1e-5,f'{k} and {j} intersect by {v} cubic mm')


    return max(overlaps,default=0.)


class Fixture:
    def __init__(self,c):
        self.base={k:c[k] for k in ('left','right')}
        loop=self.base['left']+list(reversed(self.base['right']))
        # Trim XZ edges by 0.25 mm for removable covers.
        self.passage=one(cq.Workplane('XZ',origin=(0,17,0)).polyline(loop).close().offset2D(-.25,kind='arc').extrude(34).val(),'guide relief')
        self.shared = dict(left=self.wall('left',-1),right=self.wall('right',1),
                           rear=self.plate(1),front=self.plate(-1),shaft=self.drive())
        self.pins = {f'pin_{end}_{i}':rod(PIN,*sorted((s*(PLANE-PIN_DEPTH),s*(PLANE+PIN_EXPOSED))),x,z)
                     for end,s in [('front',-1),('rear',1)] for i,(x,z) in enumerate(LOCATORS)}
        self.colors = dict(left=BONE,right=BONE,rear=NIGHT,front=NIGHT,shaft=GOLD)
        self.rot=self.rotor(c)
        self.guides=self.guide_pair(c)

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
        b = c['span']/2
        verify(0<b<HALF and FLAT+KEY_GAP<c['seat']<c['flare_z']<R,'Invalid pocket')
        cut = profile(c['cut'],-b,b)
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
            low, high = c['taper']
            v = [(s*k,22.6),(s*k,low),(s*PLANE,high),(s*PLANE,22.6)]
            prism = cq.Workplane('YZ',origin=(-24,0,0)).polyline(v).close().extrude(48).val()
            pair[name] = one(prism.intersect(self.passage).clean(),name)
        return pair

    @staticmethod
    def step(path,parts):
        asm = cq.Assembly(name='Track_cradle_H24_BE1')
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




def cylinder(radius, lo, hi):
    return cq.Solid.makeCylinder(radius, hi-lo, (0,0,lo))


def block(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1-x0, y1-y0, z1-z0, (x0,y0,z0))


def single(body):
    verify(body.isValid() and len(body.Solids())==1,'Expected one valid solid')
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
            verify(part.BoundingBox().zmax<52.00001,name)
            if name in ('front','rear','left','right'):
                verify(self.cup.distance(part)<1e-6 and self.cup.intersect(part).Volume()<1e-5,
                        'Seat contact '+name)
        verify(self.lid.distance(self.cup)<1e-6 and self.lid.intersect(self.cup).Volume()<1.e-6,'Lid fit')
        skirt = cylinder(24.3,104,107.9).cut(cylinder(22.3,103,108))
        verify(abs(skirt.distance(self.cup)-.30)<1.e-6,'Lid skirt clearance')
        # Every original + new rectangular ledge must be contained in the cup.
        for lo,hi in [(-31,-14),(14,31)]:
            verify(block(lo,hi,-15.2,15.2,52,56).cut(self.cup).Volume()<1.e-5,'X ledge')
        for lo,hi in [(-17.9,-11.9),(11.9,17.9)]:
            verify(block(-20,20,lo,hi,52,56).cut(self.cup).Volume()<1.e-5,'Y ledge')
        # Check the entire joint over the track at Z = 52.
        gap = block(-16,16,-15.2,15.2,52,56).cut(self.cup)
        verify(len(gap.Solids())==1,'Unexpected second opening')
        area = 2*(11.9*sqrt(14**2-11.9**2)+14**2*asin(11.9/14))
        verify(abs(gap.Volume()/4-area)<1.e-5,'Unexpected aperture area')
        verify(gap.cut(cylinder(14,51,57)).Volume()<1.e-5,'Uncovered corner')
        for z,r in [(60,14),(73.8,14),(77,17),(80.1,20),(106,20)]:
            for sign in (-1,1):
                verify(self.cup.isInside((sign*(r+.01),0,z)) and
                        not self.cup.isInside((sign*(r-.01),0,z)),'Internal profile')
        self.metrics.update(single_joint_opening_mm2=round(area,5),rim_to_lid_radial_mm=.30,
                neck_inner_diameter_mm=28,opening_y_mm=23.8,shoulder_X_and_Y_coverage=True,
                seat_z_mm=52,ceiling_z_mm=108,base_bodies=14)



def capsule(c):
    r=c['diameter']/2
    h=c['length']/2-r
    core=rod(r,-h,h)
    cap=[cq.Solid.makeSphere(r,(0,s*h,0),(0,s,0)) for s in (-1,1)]
    return one(core.fuse(*cap).clean().translate((0,0,c['seat']+r)),'BE1')


def inspect_step(path,c):
    parts={name:one(obj,name) for name,(obj,_) in load(path).items()}
    rotor=parts['H24_cradle']
    logs=dict(reopened_solids=len(parts),max_pair_overlap_mm3=check_pairs(parts))
    sweep=rod(R,-HALF,HALF)
    for side in ('left','right','front','rear'):
        s=-1 if side in ('left','front') else 1
        p=parts[side]
        logs['rotation_to_'+side+'_mm']=clear(sweep,p,.5 if side in ('left','right') else .4,side)
        inside=p.isInside
        if side in ('left','right'):
            (_,z0),(x1,z1),(x2,z2)=c[side]
            for z in (22.1,23,28,36.9,37.1,43,51.9):
                x=x1+(x2-x1)*max(0,z-z1)/(z2-z1)
                verify(inside((x+s*.01,0,z)) and not inside((x-s*.01,0,z)),side+' track')
        else:
            lo,hi=c['taper']
            for z in (22.65,27.9,28.1,36,43,49.8):
                y=c['lane']/2
                y+=max(0,z-lo)*(PLANE-y)/(hi-lo)
                verify(inside((0,s*(y+.01),z)) and not inside((0,s*(y-.01),z)),side+' guides')
            # Extract just the protruding wedge after export, excluding the plate.
            a,b=sorted([0,s*PLANE])
            guide=one(p.intersect(block(-28,28,a,b,22,51)).clean(),side+' guide')
            logs[side+'_guide_to_sweep_mm']=clear(guide,sweep,.6,side)
            for wall in ('left','right'):
                logs[side+'_guide_to_'+wall+'_mm']=clear(guide,parts[wall],.25,side+' '+wall)
            logs[side+'_shaft_to_cover_mm']=clear(parts['shaft'],p,.10,side+' bearing')
    logs['guide_gap_mm']=clear(parts['front'],parts['rear'],c['lane'],'guide gap')
    verify(abs(logs['guide_gap_mm']-c['lane'])<1e-5,'Guide gap')
    logs['shaft_key_mm']=clear(rotor,parts['shaft'],.15,'D bore')
    # Verify all six profile segments, including the flare intersections and chamfer starts.
    probes=[]
    for flank in c['flanks']:
        s=1 if flank[0][0]>0 else -1
        for (x,z),(x1,z1) in zip(flank,flank[1:]):
            m=(x1-x)/(z1-z)
            off=x-m*z
            high=min(z1,(-m*off+sqrt((1+m*m)*R*R-off*off))/(1+m*m))
            for t in (.04,.5,.96):
                h=z+t*(high-z)
                u=off+m*h
                verify(rotor.isInside((u+s*.01,0,h)) and not rotor.isInside((u-s*.01,0,h)),'Cradle wall')
                probes.append((u,h))
        for x,z in flank[:-1]:
            verify(any(abs(v.X-x)+abs(v.Z-z)+abs(abs(v.Y)-c['span']/2)<1e-5 for v in rotor.Vertices()),'Cradle transition')
        tip=off+m*high
        verify(any(abs(v.X-tip)+abs(v.Z-high)<1e-5 for v in rotor.Vertices()),'Opening')
    floors=[f for f in rotor.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-c['seat'])<1e-5 and abs(f.normalAt().z-1)<1e-5]
    verify(len(floors)==1,'One centered floor')
    b=floors[0].BoundingBox()
    verify(abs(b.ylen-c['span'])<1e-5 and abs(b.xlen-(c['cut'][4][0]-c['cut'][3][0]))<1e-5,'Pocket dimensions')
    verify(abs(b.xmin+b.xmax)+abs(b.ymin+b.ymax)<1e-5,'Pocket alignment')
    logs['profile_checks']=dict(offset_mm=.01,flank_probes=len(probes),wall_and_guide_profiles=True)
    logs['cradle_mm']=dict(flat_width=round(b.xlen,5),span=round(b.ylen,5),center_depth=round(R-b.zmin,5),
        opening=round(2*tip,5),opening_z=round(high,5),profile_cut_xz=c['cut'])
    obj=parts['BE1_gauge']
    bb=obj.BoundingBox()
    verify(abs(bb.ylen-c['length'])+abs(bb.xlen-c['diameter'])+abs(bb.zlen-c['diameter'])<1e-5,'Gauge dimensions')
    verify(abs(bb.zmin-c['seat'])<1e-5 and obj.distance(rotor)<1e-5,'Gauge touches the floor')
    verify(abs(bb.xmin+bb.xmax)+abs(bb.ymin+bb.ymax)<1e-5,'Centered gauge')
    through=cq.Workplane('XY',origin=(0,0,22.01)).slot2D(c['length'],c['diameter'],90).extrude(59).val()
    logs['centered_axial_descent_clearances_mm']={k:clear(through,parts[k],.13999,k+' descent')
        for k in ('left','right','front','rear','cup')}
    logs['gauge_mm']=dict(length=round(bb.ylen,5),diameter=round(bb.xlen,5),end_gap_each=round((b.ylen-bb.ylen)/2,5),
        below_uncut_drum=round(R-bb.zmax,5),floor_contact=True)
    return logs

def main():
    source=ROOT.parent/'checks'/'layout_261230_0026.json'
    c,=[v for v in json.loads(source.read_text()) if v['name']=='track.cradle.fixed' and v['pill']=='BE1']
    verify(c['tilt']==0 and c['gap']==2*PLANE and c['body_width']==2*HALF and c['sealed'],'Layout changed')
    f=Fixture(c)
    base=f.shared.copy()
    for name in ('front','rear'):
        base[name]=one(base[name].fuse(f.guides[name+'_guide']).clean(),name)
    parts={k:(s,f.colors[k]) for k,s in base.items()}
    parts.update({k:(s,CORAL) for k,s in f.pins.items()})
    parts['H24_cradle']=(f.rot,TEAL)
    cup=FillCup(parts)
    cup.verify()
    parts.update(cup=(cup.cup,'4FA1C3'),lid=(cup.lid,'175C81'),BE1_gauge=(capsule(c),'FFC451'))
    tag=datetime.now().strftime('%y%m%d_%H%M')
    path=ROOT/f'track_cradle_{tag}.step'
    verify(not path.exists(),'Use a new minute to keep prior models intact')
    verify(f.step(path,parts)==17,'Body count')
    print('Reopened',path,flush=True)
    logs=inspect_step(path,c)
    logs.update(model=path.name,source=source.name,config=c['name'],wall_xz=[c['left'],c['right']],taper_z_mm=c['taper'],
               cup=cup.metrics,min_pair_count=len(parts)*(len(parts)-1)//2)
    p=ROOT/f'geometry_checks_{tag}.json'
    with p.open('x') as out:json.dump(logs,out,indent=2)
    print(p,flush=True)
if __name__=='__main__':
    main()

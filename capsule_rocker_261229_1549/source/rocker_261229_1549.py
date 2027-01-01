"""Flip-top capsule demonstrator. All distances in mm. Only for inert test pieces.
Python 3.12 with numpy, trimesh and manifold3d. Run in a fresh folder.
World X points out the mouth, Y along each capsule, and Z up. The roof is Z=0.
"""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from math import sin, cos, asin, degrees, radians, sqrt, ceil
import argparse
import json
import numpy as np
import trimesh as tm
from manifold3d import Manifold as M


def box(x1,x2,y1,y2,z1,z2):
    assert x1<x2 and y1<y2 and z1<z2
    return M.cube((x2-x1,y2-y1,z2-z1)).translate((x1,y1,z1))


def crossrod(x,z,r,lo=-30,hi=30,n=48):
    return M.cylinder(hi-lo,r,r,n).rotate((-90,0,0)).translate((x,lo,z))


def disk(x,y,r,z1,z2):
    return M.cylinder(z2-z1,r,r,48).translate((x,y,z1))


def slab(points,y1,y2):
    return M.hull_points(np.array([(x,y,z) for x,z in points for y in (y1,y2)],float))


def round_slab(spec,y1,y2):
    return M.batch_hull([crossrod(x,z,r,y1,y2) for x,z,r in spec])


def oblong(x1,x2,y1,y2,z1,z2,r):
    return M.batch_hull([disk(x,y,r,z1,z2) for x in (x1+r,x2-r) for y in (y1+r,y2-r)])


def mesh(obj):
    raw=obj.remove_degenerates().to_mesh()
    m=tm.Trimesh(np.asarray(raw.vert_properties)[:,:3],np.asarray(raw.tri_verts),process=True)
    if not m.is_volume or m.body_count!=1:
        raise ValueError(f'Invalid part: {m.body_count} bodies, watertight={m.is_watertight}')
    return m


def on_bed(solid,rot=(0,0,0)):
    m=mesh(solid.rotate(rot))
    return m.apply_translation(-m.bounds[0])


@dataclass(frozen=True)
class Size:
    name: str
    length: float
    diameter: float
    marks: int
    @property
    def lane(self):
        return round(self.length+1.2,3), round(self.diameter+1.1,3)
    @property
    def gate(self):
        return round(self.diameter+1.05,3)

    def check(self):
        if not (22.8 <= self.length <= 26.8 and 8.45 <= self.diameter <= 10.1):
            raise ValueError('This head only targets 22.8–26.8 mm length and 8.45–10.1 mm diameter.')
        if self.diameter-.25 < 7.55 or self.gate >= 7.55+self.diameter/2:
            raise ValueError('Review slide thickness and outlet height.')

    def capsule(self,dummy=False):
        r=self.diameter/2
        a=self.length/2
        if not dummy:
            return M.batch_hull([M.sphere(r,40).translate((0,side*(a-r),0)) for side in (-1,1)])
        # Flat 5.4 mm ends with 45 degree shoulders keep the full diameter.
        # The bore permanently distinguishes each mechanical test piece.
        d=r-2.7
        t=crossrod(0,0,r,-a+d,a-d)
        tip=M.cylinder(d,2.7,r,48).rotate((-90,0,0)).translate((0,-a,0))
        t=t+tip+tip.mirror((0,1,0))
        return t-crossrod(0,0,1.45)


SIZES=[Size('00',23.4,8.56,2),Size('000',26.1,9.91,3)]
PIVOT=(-30,15.8)
MOUNTS=[(-25.5,-16),(-13.5,-16)]
BOLTS=[PIVOT,(0,3.8),*MOUNTS]


class Head:
    """A pin in two vertical slots couples the rotating cap to a guided slide."""
    swing=degrees(asin(9/20))
    def plate(self):
        # Print each half on its outside face. Positive Y half shown.
        u,v=16.35,19.2
        side=round_slab([(-43,-6.5,5),(-43,3,5),(-30,15.8,6.5),
                         (4,3.6,4),(4,-7.8,4),(-13.5,-16,5.2),(-25.5,-16,5.2)],u,v)
        side+=box(-45,8,u,v,-10,7.6)
        side+=box(-48,-44,u,v,-7,4)
        # Room for follower tabs, including at the top of travel.
        side-=box(-6,10,16,21,-24,-11.6)
        roof=box(-11,8,0,v,0,7.6)
        back=box(-48,-45,0,v,-11,4)
        sole=box(-46,-8.4,0,v,-11,-8.0)
        # Relief under the drive boss, if a slightly oversized printed pin is fitted.
        sole-=box(-44,-14,-1,6.3,-9.25,-7.9)
        track=box(-45,-8.4,10.8,v,-10.8,5)
        ledge=box(-45,-10.5,6.5,v,2,7.6)
        boss=round_slab([(-30,15.8,6.5),(-40,5,2.5),(-16,5,2.5)],6.5,v)
        p=side+roof+back+sole+track+ledge+boss
        for x,z in BOLTS:
            p-=crossrod(x,z,1.76)
        return p

    def slide(self):
        # Flat underside, front tongue and a slotted fork. Rear and roof are stops.
        s=box(-45,-7.6,-10.4,10.4,-7.55,-.45)+box(-45,-29,-10.4,10.4,-7.55,1.55)
        s-=box(-46,-29,-6.55,6.55,-9,3)
        s-=round_slab([(-39,-4.33,1.81),(-39,-1.92,1.81)],-12,12)
        # Small chamfers remove the sharp leading edges of the temporary floor.
        s-=slab([(-8.4,-7.56),(-7.5,-7.56),(-7.5,-6.66)],-12,12)
        s-=slab([(-8.3,-.44),(-7.5,-.44),(-7.5,-1.24)],-12,12)
        return s

    def cap(self):
        y1,y2=-6,6
        p=(*PIVOT,5)
        t=(-39,15.8-sqrt(319),3.6)
        lever=round_slab([p,t],y1,y2)
        # The front lip swings up and away as the lower crank advances.
        hood=round_slab([p,(9.9,13.5,3.3),(-14,18,4)],y1,y2)
        lip=round_slab([(10.8,13.6,2.15),(11.3,-4.8,1.95)],y1,y2)
        pad=round_slab([(-28,17,4.3),(-17,33,5.7),(-12,31,4.7),(-9,16,4)],y1,y2)
        w=lever+hood+lip+pad
        w-=crossrod(*PIVOT,1.79)
        w-=crossrod(*t[:2],1.75)
        w-=round_slab([(-20,20,2.3),(-15.3,20,2.3),(-16.1,27,2.3)],-7,7)
        for j in range(4):
            w-=crossrod(-7.58+.57*j,28-2.65*j,.83)
        return w

    @staticmethod
    def motion(fraction):
        a=Head.swing*(1-2*fraction)
        stroke=9-20*sin(radians(a))
        return a-Head.swing, stroke, 15.8-20*cos(radians(a))

    def at(self,fraction,base=None):
        if base is None:
            base=(self.cap(),self.slide())
        angle,dx,pin_z=self.motion(fraction)
        cap=base[0].translate((30,0,-15.8)).rotate((0,angle,0)).translate((-30,0,15.8))
        return dict(cap=cap,slide=base[1].translate((dx,0,0)),
                    pin=crossrod(-39+dx,pin_z,1.5,-10,10))

    def fixed(self):
        right=self.plate()
        return dict(right=right,left=right.mirror((0,1,0)))

    def hardware(self):
        out={}
        for i,(x,z) in enumerate(BOLTS):
            shaft=crossrod(x,z,1.5,-19.2,25.8)
            head=crossrod(x,z,2.8,-22.1,-19.2)-crossrod(x,z,1.47,-22.4,-20.5,6)
            nut=crossrod(x,z,3.18,19.2,22,6)
            out[f'bolt{i}']=shaft+head+nut
        return out


class Magazine:
    def __init__(self,size,count):
        size.check()
        self.size=size
        self.count=count
        self.length=max(48,ceil(size.diameter*count+18))
        L,W=size.lane
        self.x,self.y=W/2,L/2

    def tube(self):
        x,y=self.x,self.y
        # Two side openings run up from the loading end. The bridges are 4.9 mm.
        s=oblong(-8,8,-16,16,-self.length,-.35,1.8)
        # Mount grows at 45 degrees so the bottom of the tube can go on the bed.
        s+=slab([(-30,-11.45),(-30,-20.5),(-7,-43.5),(-7,-11.45)],-16,16)
        s-=box(-x,x,-y,y,-self.length-1,1)
        s-=box(x-.3,9,-y-.22,y+.22,-self.size.gate,1)
        s-=box(-9,-x+.35,-11.35,11.35,-8.45,1)
        s-=box(-2.45,2.45,-18,18,-self.length-1,-18.45)
        for a,b in MOUNTS:
            s-=crossrod(a,b,1.79)
        # Lightening window in the rear gusset.
        s-=round_slab([(-21,-22.7,1.7),(-12,-22.7,1.7),(-12,-31.7,1.7)],-17,17)
        # Sight opening on the front face.
        w=round_slab([(-self.length+13,0,1.9),(-16.3,0,1.9)],3,10)
        s-=w.rotate((0,-90,0)).rotate((0,0,-90))
        # Index dots are through-holes in the front wall.
        for j in range(self.size.marks):
            cy=4.5*(j-(self.size.marks-1)/2)
            s-=disk(0,cy,1.15,3,10).rotate((0,90,0)).translate((0,0,-self.length+5))
        return s

    def follower(self):
        x,y=self.x-.48,self.y-.52
        p=oblong(-x,x,-y,y,-14.4,0,1)
        p+=box(-2,2,-25.5,25.5,-14.4,-10.4)
        for j in (-1,1):
            p+=oblong(-3.8,3.8,j*24.5-1.8,j*24.5+1.8,-14.4,-8.4,.8)
        for j in range(self.size.marks):
            p-=disk(0,4.7*(j-(self.size.marks-1)/2),1.25,-16,1)
        return p

    def stack(self,n=None,advance=0,dummies=False):
        """Illustrative, manually held stack. Translation only, no dynamics."""
        n=self.count if n is None else n
        d=self.size.diameter
        c=self.size.capsule(dummies)
        pieces={f'test{j}':c.translate((advance if j==0 else 0,0,-d*(j+.5))) for j in range(n)}
        pieces['follower']=self.follower().translate((0,0,-n*d))
        return pieces


def gauge(sizes):
    # Two rows of rectangular cutouts reproduce the vertical magazine bores.
    g=oblong(-21,17,-8*len(sizes),8*len(sizes),0,4,2)
    for i,size in enumerate(sizes):
        yc=(len(sizes)-1-2*i)*8
        a,b=size.lane
        g-=box(-a/2,a/2,yc-b/2,yc+b/2,-1,5)
        for j in range(size.marks):
            g-=disk(-17.3,yc+3.9*(j-(size.marks-1)/2),1.2,-1,5)
    return g


def drive_pin():
    # Print sideways, with a flat to keep the pin on the bed.
    return crossrod(0,0,1.5,-10,10) ^ box(-2,2,-11,11,-1.12,2)


def spool():
    # Optional outboard guide, one at each end of the roof bolt.
    return (disk(0,0,4.65,0,1.6)+disk(0,0,2.85,0,4.6))-disk(0,0,1.78,-1,5)


class PrintKit:
    """Export exact single parts and grouped, bed-oriented STL plates."""
    def __init__(self,folder,stamp):
        self.folder=folder
        self.stamp=stamp
        self.results={}
        self.parts={}
        self.h=Head()

    def write(self,sub,name,items):
        out=self.folder/sub
        out.mkdir(exist_ok=True,parents=True)
        path=out/(name+'_'+self.stamp+'.stl')
        if path.exists():
            raise FileExistsError(path)
        assembled=tm.util.concatenate(items)
        assembled.export(path)
        reread=tm.load_mesh(path)
        if not reread.is_volume or reread.body_count!=len(items):
            raise ValueError(f'Check {path}: {reread.body_count} of {len(items)} bodies')
        self.results[path.name]=dict(bodies=len(items),bounds_mm=reread.extents.round(3).tolist(),
                                     closed_positive_volume=True,triangles=len(reread.faces))

    def part(self,key,solid,rot=(0,0,0)):
        self.parts[key]=on_bed(solid,rot)
        self.write('parts',key,[self.parts[key]])

    def plate(self,name,rows):
        pieces=[]
        y=0
        for row in rows:
            x=h=0
            for key in row:
                m=self.parts[key].copy().apply_translation([x,y,0])
                pieces.append(m)
                x+=m.extents[0]+6
                h=max(h,m.extents[1])
            y+=h+6
        self.write('plates',name,pieces)

    def export(self,sizes):
        (self.folder/'checks').mkdir(exist_ok=True,parents=True)
        self.part('plate_left',self.h.fixed()['left'],(90,0,0))
        self.part('plate_right',self.h.fixed()['right'],(-90,0,0))
        self.part('rocker',self.h.cap(),(90,0,0))
        self.part('pusher',self.h.slide())
        self.part('pin',drive_pin())
        self.part('spool',spool())
        self.part('gauge',gauge(sizes))
        self.plate('00_fit_gauge',[['gauge']])
        for spec in sizes:
            k=spec.name
            f='follower_'+k
            d='dummy_'+k
            self.part(d,spec.capsule(True),(90,0,0))
            self.part(f,Magazine(spec,3).follower())
            for capacity in (3,7):
                tube='magazine_'+k+'_'+str(capacity)
                self.part(tube,Magazine(spec,capacity).tube())
                if capacity==3:
                    self.plate('01_short_'+k,[['plate_left','plate_right',tube],
                              ['rocker','pusher',f,'pin','pin',d,d,d]])
                else:
                    self.plate('02_long_swap_'+k,[[tube,f]+[d]*7])
        self.plate('03_optional_spools',[['spool','spool']])
        (self.folder/'checks'/('meshes_'+self.stamp+'.json')).write_text(json.dumps(self.results,indent=2)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--size',type=float,nargs=2,metavar=('LENGTH','DIAMETER'),
                    help='Make one custom family within the supported mechanical range, mm')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=args.output or Path('rocker_'+stamp)
    if folder.exists():
        raise FileExistsError('Select a new output folder to preserve previous runs.')
    sizes=[Size('custom',*args.size,1)] if args.size else SIZES
    for s in sizes:
        s.check()
    kit=PrintKit(folder,stamp)
    kit.export(sizes)
    print('Verified',len(kit.results),'STL files in',folder.resolve())

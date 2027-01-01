"""Nose-first bench demonstrator. Python 3.12, manifold3d, trimesh, and numpy.
X increases toward the outlet, Y along each axle, Z up. Millimeters.
All parts are for inert samples. Spring and printed fits are untested.
"""
from dataclasses import dataclass
from math import sin, cos, radians, degrees, atan2, hypot, tan, pi
from datetime import datetime
from pathlib import Path
import json
import argparse
import numpy as np
import trimesh as tm
from manifold3d import Manifold as M


def box(a,b,c,d,e,f):
    assert a<b and c<d and e<f
    return M.cube((b-a,d-c,f-e)).translate((a,c,e))


def yrod(x,z,r,lo=-25,hi=25,n=48):
    return M.cylinder(hi-lo,r,r,n).rotate((-90,0,0)).translate((x,lo,z))


def zrod(x,y,r,lo,hi,n=48):
    return M.cylinder(hi-lo,r,r,n).translate((x,y,lo))


def plate(points,y1,y2):
    return M.hull_points(np.array([(x,y,z) for x,z in points for y in (y1,y2)],float))


def outline(spec,lo,hi):
    return M.batch_hull([yrod(x,z,r,lo,hi) for x,z,r in spec])


def oblong(x1,x2,y1,y2,z1,z2,r):
    return M.batch_hull([zrod(a,b,r,z1,z2) for a in (x1+r,x2-r) for b in (y1+r,y2-r)])


def mesh(obj):
    raw=obj.remove_degenerates().to_mesh()
    m=tm.Trimesh(np.asarray(raw.vert_properties)[:,:3],np.asarray(raw.tri_verts),process=True)
    if not m.is_volume or m.body_count!=1:
        raise ValueError(f'Check solid: {m.body_count} bodies, watertight={m.is_watertight}')
    return m


def pair(k,p):
    return {k+'_R':p,k+'_L':p.mirror((0,1,0))}


def pin(x,z,r,half,end,outer=2.8):
    """Simplified screw and nut envelopes including exposed thread."""
    return (yrod(x,z,r,-half,end-half)+yrod(x,z,outer,-half-2.4,-half)
            +yrod(x,z,outer*1.12,half,half+2.5,6))


PX,PZ=-9.2,18.5
STROKE=31.4
ANGLE=degrees(atan2(STROKE/2,PZ))
RMAX=hypot(STROKE/2,PZ)
ROOF=4.1
BACK=-14.6
PARK=-47.4
SEAT=-99.0
FOLLOW_H=14
MAG_PIN=(-19.6,-15.0)
PARK_PIN=(-5.6,PARK-6.6)
LOCK=(PX-9.7*tan(radians(ANGLE)),8.8)
THETA=64.0
PIVOT=(PX,0,PZ)


def around(obj,angle):
    return obj.translate((-PX,0,-PZ)).rotate((0,-angle,0)).translate(PIVOT)


def radial(obj,angle):
    return obj.rotate((0,-angle,0)).translate(PIVOT)


def point(u,v,theta):
    t=radians(theta)
    return PX+u*cos(t)-v*sin(t), PZ+u*sin(t)+v*cos(t)


class Head:
    # The transverse drive pin follows straight slots in the housing and
    # radial slots in the rotating arms. The grooves keep the shoe level.
    housing_bolts=((-32.6,9.1),(11.4,8.25),(-32.6,-7.2))
    cover_bolts=((19.7,2.5),(6.5,19.5))

    def shell(self):
        y=9.0
        s=outline([(-34,-6.7,3.8),(-34,10,3.8),(-24,10,3.8),
                   (12.5,8,3.65),(12.5,-6,3.65),(-21,-16,3.6),(12,-16,3.6)],0,y)
        s+=box(-37.8,16.15,0,y,-9.5,12.0)
        s+=box(-24.6,16.15,0,y,-19.6,-4.2)
        s+=outline([(PX,PZ,4.8),(-23,9,3.0),(5,8,3.0)],3.05,y)
        # A shelf below the fixed torsion leg. It bears near radius 12.7.
        s-=box(-45,10,-1,3.05,13.45,30)
        s+=box(-24,-19,0,9,12.4,PZ-3.29)
        # An enclosed pocket shields the end of the stationary spring leg.
        shield=box(-37.8,-19.25,0,9,12.3,18.45)
        shield-=box(-36.1,-18.75,-1,3.05,13.65,16.68)
        s+=shield
        s-=yrod(PX,PZ,2.25)
        # The magazine is inserted from below. A narrow rear lug takes one pin.
        s-=box(-23.75,16.6,-1,7.1,-23,-10.1)
        s-=box(-16.15,16.6,-1,7.1,-22,-3.46)
        s+=box(16.0,18.2,0,y,-19.6,-8.35)
        s-=box(-4.15,4.15,-1,10,-24,-10.7)
        # Rear stop and slide channel.
        s-=box(-35.2,18,-1,5.65,-3.73,ROOF)
        s-=box(-35.2,18,5.3,7.30,-2.48,2.48)
        s-=outline([(PX-STROKE/2,0,1.77),(PX+STROKE/2-.15,0,1.77)],0,12)
        for x,z in (*self.housing_bolts,MAG_PIN,LOCK):
            s-=yrod(x,z,1.76)
        return s

    def shoe(self):
        tail=BACK-20.6
        a=box(tail,BACK,-5.23,5.23,-3.15,3.68)
        # Runners have 45-degree undersides for printing on the flat sole.
        rail=M.hull_points(np.array([(x,y,z) for x in (tail+.3,BACK-.25) for y,z in
                     [(5,-2.05),(5.45,-2.05),(6.86,-.64),(6.86,2.03),(5,2.03)]]))
        a+=rail+rail.mirror((0,1,0))
        a-=plate([(tail-.1,-3.3),(tail+2.1,-3.3),(tail-.1,-1.1)],-8,8)
        a-=plate([(BACK+.1,-3.3),(BACK-1.05,-3.3),(BACK+.1,-2.15)],-8,8)
        return a-yrod(PX-STROKE/2,0,1.73)

    def lever(self):
        # One outer cheek, its half of the hood, and a shutter over the outlet.
        a,b=9.45,12.3
        x0,z0=point(0,-RMAX,-ANGLE)
        arm=outline([(PX,PZ,4.5),(x0,z0,3.85)],a,b)
        arm-=outline([(x0,z0,1.77),(*point(0,-PZ+.25,-ANGLE),1.77)],8.5,13)
        # The hood bridges the motion arms. A central slot surrounds the long
        # live leg. Its bearing face is 3.29 mm from the nominal tangent axis.
        arch=outline([(PX,PZ,4.5),(19.7,19.4,3.1),(19.7,17.4,3.1)],a,b)
        arch+=outline([(2,18.8,3),(19.7,19.4,3.1),(19.7,17.4,3.1)],0,b)
        lip=outline([(19.7,19.4,3.1),(19.7,0,3.1),(19.7,-1.2,2.9)],0,b)
        top=radial(outline([(4,-4,3.4),(24,-4,3.4),(23,1,3.4),(4,1,3.4)],3.05,b),THETA)
        bridge=radial(box(7,27,0,12.3,-7.3,-3.29),THETA)
        guard=radial(box(5,27,0,12.3,1.2,4.25),THETA)
        hole=radial(box(1,30,-1,3.05,-3.29,1.2),THETA)
        p=arm+arch+lip+top+bridge+guard
        p-=hole
        # Join the pad to the arch on the outside faces.
        p+=outline([(PX,PZ,3.9),(6.5,19.5,3.6),(*point(16,-4,THETA),3.1)],a,b)
        for j in range(4):
            p-=radial(yrod(12.8+3.1*j,-7.48,.85),THETA)
        p-=yrod(PX,PZ,10.8,-1,9.45)
        p-=yrod(PX,PZ,2.27)
        for x,z in (*self.cover_bolts,LOCK):
            p-=yrod(x,z,1.78)
        return p

    def fixed(self):
        return pair('shell',self.shell())

    def rocking(self):
        return pair('hood',self.lever())

    @staticmethod
    def travel(f):
        return STROKE/2+PZ*tan(radians(ANGLE*(2*f-1)))

    def moving(self,f,lever=None,shoe=None):
        lever=lever or self.rocking()
        angle=2*ANGLE*f
        dx=self.travel(f)
        return {**{k:around(m,angle) for k,m in lever.items()},
                'shoe':(self.shoe() if shoe is None else shoe).translate((dx,0,0)),
                'axle':pin(PX-STROKE/2+dx,0,1.5,12.55,30)}

    def bolts(self):
        static={f'case{i}':pin(x,z,1.5,9,22) for i,(x,z) in enumerate(self.housing_bolts)}
        static['pivot']=pin(PX,PZ,2,12.55,30,3.5)
        hood={f'hoodbolt{i}':pin(x,z,1.5,12.3,30) for i,(x,z) in enumerate(self.cover_bolts)}
        return static,hood


@dataclass(frozen=True)
class Sample:
    name: str
    length: float
    width: float
    thick: float
    dots: int
    flat: bool=False

    def solid(self,printable=False):
        l,w,d=self.length,self.width,self.thick
        if self.flat:
            p=oblong(-l/2,l/2,-w/2,w/2,-d/2,d/2,w/2-.02)
            return p-zrod(0,0,1.62,-8,8) if printable else p
        a,r=l/2,w/2
        if not printable:
            return M.batch_hull([M.sphere(r,40).translate((k*(a-r),0,0)) for k in (-1,1)])
        b=r-2.7
        t=M.cylinder(2*a-2*b,r,r,48,center=True)
        tip=M.cylinder(b,2.7,r,48).translate((0,0,-a))
        return (t+tip+tip.mirror((0,0,1))-zrod(0,0,1.50,-20,20)).rotate((0,90,0))


SAMPLES=[Sample('00',23.4,8.56,8.56,2),Sample('000',26.1,9.91,9.91,3),
         Sample('oval',18.0,9.4,8.4,1,True)]


class Magazine:
    """Two or four test pieces. The complete spring assembly stays inside."""
    def __init__(self,s,count=4):
        if not (17<=s.length<=26.4 and 8.2<=s.width<=10.1 and 8.25<=s.thick<=10):
            raise ValueError('Review the receiver, lane, and follower before changing the size range.')
        if count not in (2,4):raise ValueError('Only two or four pieces supported.')
        self.count=count
        self.park=-27.1 if count==2 else PARK
        self.park_pin=(-5.6,self.park-6.6)
        self.seat=-59.5 if count==2 else SEAT
        self.s=s
        self.l=(s.length+1.1)/2
        self.w=(s.width+1.0)/2
        self.lip=ROOF-s.thick-.75

    def channel(self,z1,z2,inset=0):
        # Local central relief for the guided coil stack. At the two ends
        # the tighter rectangular rails center the payload.
        a=self.l-inset
        b=self.w-inset
        return box(-a,a,-b,b,z1,z2)+zrod(0,0,6.09-inset,z1,z2,64)

    def body(self):
        # Base on bed. The stepped collar keys to the common head.
        p=oblong(-15.75,15.75,-8.15,8.15,self.seat-8,-20.1,2.15)
        p+=oblong(-15.75,15.75,-6.77,6.77,-21,self.lip,1.0)
        p+=plate([(-23.34,-10.62),(-23.34,-18.6),(-15.15,-26.8),(-15.15,-10.62)],-6.77,6.77)
        p-=self.channel(self.seat-10,2)
        p-=yrod(*MAG_PIN,1.76)
        p-=outline([(0,-14.1,1.84),(0,self.park-10.65,1.84)],-12,12)
        p-=yrod(*self.park_pin,1.80)
        for x in (-5.8,5.8):
            p-=yrod(x,self.seat-4,1.76)
        # Dot codes on the discharge face, away from the spring stack.
        for j in range(self.s.dots):
            p-=zrod(0,(j-(self.s.dots-1)/2)*3.7,1.1,14.4,17).rotate((0,90,0)).translate((0,0,-30))
        return p

    def follower(self):
        p=self.channel(-FOLLOW_H,0,.49)
        p+=zrod(0,0,4.45,-FOLLOW_H-6.25,-13.6)
        p-=yrod(0,-10,1.76)
        p-=yrod(-5.6,-6.6,1.78)
        return p

    def guide(self):
        return self.channel(0,1.9,.53)+zrod(0,0,4.45,1.7,8.15)

    def base(self):
        p=self.channel(self.seat-8,self.seat,.32)+zrod(0,0,4.45,self.seat-.2,self.seat+6.25)
        return p-yrod(-5.8,self.seat-4,1.77)-yrod(5.8,self.seat-4,1.77)

    def hardware(self):
        return {f'foot{i}':pin(x,self.seat-4,1.5,8.17,22) for i,x in enumerate((-5.8,5.8))}

    def cap(self):
        # Print inverted. Holds a parked magazine between swaps.
        p=oblong(-25.75,18.2,-9.2,9.2,-19.6,-1.5,2.2)
        return p-box(-23.86,16.24,-7.2,7.2,-21,-3.65)-yrod(*MAG_PIN,1.76)-box(-4.1,4.1,-12,12,-21,-10)

    def gaps(self,top):
        if self.count==2:return [(self.seat,top-FOLLOW_H)]
        mid=(SEAT+top-FOLLOW_H)*.5
        return [(SEAT,mid-1.9),(mid+1.9,top-FOLLOW_H)]

    def insert(self,top,hardware=True):
        mid=self.gaps(top)[0][1]+1.9
        q=self.guide()
        p={'follower':self.follower().translate((0,0,top)),
           'upper':q.translate((0,0,mid)),
           'lower':q.mirror((0,0,1)).translate((0,0,mid))}
        if self.count==2:
            del p['upper'],p['lower']
        if hardware:p['pull']=pin(0,top-10,1.5,8.45,22)
        return p

    def stack(self,n=4,top=None,dx=0,printed=False):
        c=self.s.solid(printed)
        if top is None:top=ROOF-n*self.s.thick
        return {f'pill{i}':c.translate((dx if i==0 else 0,0,top+(n-i-.5)*self.s.thick))
                for i in range(n)}

    def cassette(self,hardware=True):
        p={'mag':self.body(),'foot':self.base()}
        if hardware:p.update(self.hardware())
        return p


def key(long=False):
    # Flat on bed. The loop gives purchase without requiring tools.
    p=yrod(0,0,1.55,-11,18.95 if long else 12.65)
    ring=zrod(0,-13.15,3.6,-1.17,1.5)-zrod(0,-13.57,1.8,-2,2)
    shaft=((p+ring)^box(-6,6,-20,20,-1.17,2)).translate((0,-3.1 if long else 0,0))
    # Removable, optional 2 x 1 mm rubber ring on the exposed end.
    yc=13.95 if long else 10.65
    relief=yrod(0,0,2,yc-.73,yc+.73)-yrod(0,0,1.2,yc-.76,yc+.76)
    return shaft-relief


def at_key(pos):
    return key(pos==LOCK).translate((pos[0],0,pos[1]))


def leg(mobile,f):
    """Nominal tangent wire, outside the coiled span. Both legs sit on pads."""
    if mobile:
        return radial(M.cylinder(25.4,.29,.29,20).rotate((0,90,0)).translate((0,-1.65,-3)),THETA+2*ANGLE*f)
    return M.cylinder(25.4,.29,.29,20).rotate((0,-90,0)).translate((PX,1.65,PZ-3))


def feed_envelope(mag,top):
    return {f'spring{i}':zrod(0,0,5.565,a,b,64)-zrod(0,0,5.105,a-.2,b+.2,64)
            for i,(a,b) in enumerate(mag.gaps(top))}


def turn_envelope(f):
    return {'coil':yrod(PX,PZ,3.30,-2.25,2.25)-yrod(PX,PZ,2.34),
            'fixedleg':leg(False,f),'liveleg':leg(True,f)}


def bed(solid,angle=(0,0,0)):
    m=mesh(solid.rotate(angle))
    return m.apply_translation(-m.bounds[0])


class Kit:
    def __init__(self,root,stamp):
        self.root=root
        self.stamp=stamp
        self.parts={}
        self.log={}

    def write(self,sub,name,objects):
        path=self.root/sub/f'{name}_{self.stamp}.stl'
        path.parent.mkdir(exist_ok=True,parents=True)
        if path.exists():
            raise FileExistsError(path)
        tm.util.concatenate(objects).export(path)
        model=tm.load_mesh(path)
        if not model.is_volume or model.body_count!=len(objects):
            raise ValueError(f'Invalid model {path}: {model.body_count} bodies')
        self.log[path.name]=dict(bodies=len(objects),extents_mm=model.extents.round(3).tolist(),
                                 triangles=len(model.faces),closed_positive_volume=True)

    def add(self,name,solid,angle=(0,0,0)):
        self.parts[name]=bed(solid,angle)
        self.write('parts',name,[self.parts[name]])

    def layout(self,name,rows):
        pieces=[]
        y=0
        for row in rows:
            x=height=0
            for k in row:
                p=self.parts[k].copy().apply_translation([x,y,0])
                pieces.append(p)
                height=max(height,p.extents[1])
                x+=p.extents[0]+7
            y+=height+7
        self.write('plates',name,pieces)

    def build(self,samples):
        h=Head()
        for k,v in (h.fixed()|h.rocking()).items():
            self.add(k,v,(-90 if k.endswith('_R') else 90,0,0))
        self.add('shoe',h.shoe())
        self.add('short_pin',key())
        self.add('long_pin',key(True))
        self.add('spare_cover',Magazine(samples[0]).cap(),(180,0,0))
        self.layout('01_common_head',[['shell_R','shell_L','shoe'],['hood_R','hood_L','long_pin','short_pin']])
        self.layout('03_spare_cover',[['spare_cover','short_pin']])
        for s in samples:
            m=Magazine(s)
            label=s.name
            k=[a+'_'+label for a in ('tube','follower','base','separator','test')]
            self.add(k[0],m.body())
            self.add(k[1],m.follower(),(180,0,0))
            self.add(k[2],m.base())
            self.add(k[3],m.guide())
            self.add(k[4],s.solid(True),(0,0,0) if s.flat else (0,-90,0))
            self.add('short_tube_'+label,Magazine(s,2).body())
            self.layout('02_pair_'+label,[['short_tube_'+label,k[1],k[2],'short_pin'],[k[4]]*2])
            self.layout('02_four_'+label,[[k[0],k[1],k[2],k[3],k[3],'short_pin'],[k[4]]*4])
        (self.root/'checks').mkdir(exist_ok=True)
        (self.root/'checks'/f'meshes_{self.stamp}.json').write_text(json.dumps(self.log,indent=2)+'\n')
        print('Verified',len(self.log),'STLs in',self.root.resolve())


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--capsule',nargs=2,type=float,metavar=('LENGTH','DIAMETER'))
    args=ap.parse_args()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=args.output or Path('end_feed_'+stamp)
    if folder.exists():raise FileExistsError('Choose a new folder to keep previous models.')
    samples=SAMPLES
    if args.capsule:
        length,d=args.capsule
        samples=[Sample('custom',length,d,d,1)]
    Kit(folder,stamp).build(samples)

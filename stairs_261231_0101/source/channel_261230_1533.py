"""Feed modules. Positive y points to the drum. For the walking feeder y = r sin(wt), z = r cos(wt)."""
from dataclasses import dataclass,replace
import numpy as np
@dataclass(frozen=True)
class Channel:
    style:str='plain'
    margin:float=0
    shoulder:float=0
    datum_offset:float=0
    hz:float=0
    ry:float=0
    rz:float=0
    phase:int=-1
    lift:float=0
    push:float=0
    delay:int=0
    gap:float=.55
    teeth:int=5
    relief:float=3.6
    rise:float=11
    bank:float=.85
    roof:float=0
    entry:float=-40
    extra:float=0
    grade:float=.52
    skew:float=0
    stagger:float=0
W=Channel('walk',hz=6,ry=2.7,rz=2.7)
cases=dict(reference=Channel(),orbit=W,static_teeth=replace(W,ry=0,rz=0,hz=0),
   smooth_orbit=replace(W,teeth=1,relief=0),together=replace(W,phase=1),
   vertical=replace(W,ry=0),backward=replace(W,ry=-2.7),
   shallow=replace(W,rise=5),tall=replace(W,rise=15),fine=replace(W,teeth=7,relief=2.7),
   coarse=replace(W,teeth=4,relief=4.6),offset=replace(W,stagger=.5),
   fast=replace(W,hz=10),slow=replace(W,hz=3),open_orbit=replace(W,roof=4),
   canopy=Channel(hz=5,lift=5),pulse=Channel(hz=8,lift=3),relief=Channel(roof=3),
   taller=Channel(roof=6),short=Channel(entry=-34),long=Channel(entry=-48,extra=5),
   paddle=Channel(hz=6,push=6),recover=Channel(hz=5,lift=5,delay=1),
   crown=Channel(hz=6,lift=5,push=6),
   steep=Channel(grade=.70),soft_v=Channel('ramp',bank=.70),skew=Channel('ramp',skew=.45,bank=1.15),
   high_lift=Channel(hz=5,lift=8),lift_late=Channel(hz=5,lift=8,delay=1),
   both=replace(W,hz=7,lift=5))
for g in (.15,.35,.55,.75,.9):
    cases[f'gap{round(g*100)}']=replace(W,gap=g)
def piece(i,label,v,move=0):
    return dict(id=i,role=label,vertices=v,rotor=0,move=move)
def plate(i,label,x1,x2,y1,y2,floor,top,move=0):
    def h(f,x,y):return f(x,y) if callable(f) else f
    return piece(i,label,[[x,y,h(f,x,y)] for x in (x1,x2) for y in (y1,y2) for f in (floor,top)],move)
def channel(name,dr,g):
    c=cases[name]
    walk=c.style=='walk'
    dia=8.56 if dr=='H24' else 7.60
    lip=-12.675 if dr=='H24' else -11.775
    j=lip-9
    gap_z=14.2272 if dr=='H24' else 13.1661
    def bed(y):return 25.98+(j-y)*c.grade
    erase=set()
    add=[]
    if walk:
        erase.update([54,59,60,61,68,94])
        add.extend([plate(54,'rear_wall',-31,31,-77.2,-73.2,-1,88),
         plate(68,'rail_left',-20,-16,-73.2,lip,-1,88),plate(94,'rail_right',16,20,-73.2,lip,-1,88),
         plate(59,'safety_bed',-16,16,-73.2,j,-2,1)])
        a=-73.2+3.05
        b=j-3.05
        inner=c.gap*dia/2 if c.gap>0 else -c.gap/2
        outer=9.45
        pitch=(b-a)/c.teeth
        def datum(y):return 25.98+c.datum_offset-c.rise*(b-y)/(b-a)
        for m,sign in [(1,-1),(2,1)]:
            k=59+m
            y0=a-(c.stagger*pitch if m==2 else 0)
            # With positive relief the tread drops, then rises at the step. Negative relief reverses this.
            for i in range(c.teeth+1):
                l=y0+i*pitch;u=l+pitch
                y1=max(l,a);y2=min(u,b)
                if y2-y1<1e-6:continue
                def top(x,y):return datum(y)+c.bank*(abs(x)-inner)+c.relief*(.5-(y-l)/pitch)
                part=plate(k,'finger',sign*inner,sign*outer,y1,y2,4.2,top,m if c.ry or c.rz else 0)
                assert min(v[2] for v in part['vertices'][1::2])>4.2
                if not c.margin:
                    add.append(part)
                else:
                    rim=(dia+c.margin)/2
                    if not c.shoulder:
                        # A convex half tooth capped at the edge of the V.
                        verts=[[sign*x,y,z] for x in (inner,rim,outer) for y in (y1,y2) for z in (4.2,top(min(x,rim),y))]
                        add.append(piece(k,'capped_v',verts,part['move']))
                    else:
                        # A second prism, rigidly joined to this half, makes a shoulder.
                        add.append(plate(k,'vee',sign*inner,sign*rim,y1,y2,4.2,top,part['move']))
                        add.append(plate(k,'shoulder',sign*rim,sign*outer,y1,y2,4.2,lambda x,y: top(rim,y)+c.shoulder,part['move']))
            def fixed(x,y):
                if c.margin:return datum(y)+c.bank*((dia+c.margin)/2-inner)+c.shoulder+.4*(abs(x)-outer)
                return datum(y)+c.bank*(abs(x)-inner)
            add.append(plate(k,'outrigger',sign*(outer+.2),sign*16,-73.2,j,1,fixed))
    elif c.style in ('ramp','tap') or c.grade!=.52:
        erase.update([59,60,61])
        add.append(plate(59,'approach',-16,16,-73.2,j,23,lambda x,y:bed(y)))
        for sign,k in [(-1,60),(1,61)]:
            bank=(c.bank+sign*c.skew) if c.style=='ramp' else 1.2
            parts=[(-73.2,j,0)]
            if c.style=='tap':
                parts=[(-73.2,-62,0),(-61.9,-41.2,k-59 if c.rz else 0),(-41.1,j,0)]
            for start,end,moving in parts:
                # Banks have a vertical skirt below the sloped contact face.
                levels=[(1.8,-4),(16,-4),(16,bank*14.2),(1.8,0)] if c.style=='tap' and start<-41.15 else [(1.8,0),(16,0),(16,bank*14.2)]
                add.append(piece(k,'bank',[[sign*x,y,bed(y)+d] for y in (start,end) for x,d in levels],moving))
    if walk or c.entry!=-40 or c.roof or c.extra or c.lift or c.grade!=.52:
        erase.update([65,66,67])
        path=[(c.entry,(42 if walk else bed(c.entry)+24)+c.extra+c.roof),
              (-30,(39.6 if walk else bed(-30)+gap_z)+c.roof),(j,25.98+gap_z+c.roof),(lip,24+gap_z+c.roof)]
        for i,((y1,z1),(y2,z2)) in enumerate(zip(path,path[1:])):
            def low(x,y):return z1+(z2-z1)*(y-y1)/(y2-y1)
            add.append(plate(65+i,'cover',-16,16,y1,y2,low,78 if c.lift else 88,3 if c.lift else 0))
    if c.push:
        add.append(plate(54,'pusher',-7,7,-73.2,-71.2,64,83,4))
    return [o for o in g if not o['rotor'] and o['id'] not in erase]+add+[o for o in g if o['rotor']]

# Revision after the low canopy showed large forced penetrations.
free=replace(W,roof=9)
for g in (.15,.35,.55,.75,.9):
    cases[f'free{round(g*100)}']=replace(free,gap=g)
cases.update(air6=replace(W,roof=6),air12=replace(W,roof=12),
    stilled=replace(free,ry=0,rz=0,hz=0),polished=replace(free,teeth=1,relief=0),
    joint=replace(free,phase=1),wrongway=replace(free,ry=-2.7),
    shuttle=replace(free,ry=0),mild=replace(free,ry=1.6,rz=1.6,relief=2.7),
    lowteeth=replace(free,relief=1.8),openfast=replace(free,hz=9),airfine=replace(free,teeth=7,relief=2.7),
    straddle=replace(free,stagger=.5),incline=replace(free,rise=15),shallower=replace(free,rise=5),
    narrow=replace(free,bank=1.35),broad=replace(free,bank=.4),
    abrupt=Channel(grade=.78),short_steep=Channel(grade=.7,entry=-34),compact=Channel(grade=.7,entry=-32),
    wide_steep=Channel('ramp',grade=.7,bank=.80),short_v=Channel('ramp',entry=-34,bank=1.40),
    side=Channel('tap',hz=7,rz=1.3),side_short=Channel('tap',entry=-34,hz=7,rz=1.3),
    side_steep=Channel('tap',grade=.7,hz=7,rz=1.3),side_high=Channel('tap',hz=5,rz=2.5),
    side_still=Channel('tap'))
# Gap is fixed in mm for both sizes in this block.
for g in (1.2,2.8,4.4,6.,7.2):
    cases[f'mm{round(g*10)}']=replace(cases['mild'],gap=-g)
cases.update(locked=replace(cases['mm44'],ry=0,rz=0,hz=0),
    bare=replace(cases['mm44'],teeth=1,relief=0),
    reverse=replace(cases['mm44'],ry=-1.6),
    high=replace(cases['mm44'],hz=11),
    moderate=replace(cases['mm44'],roof=7),
    up_only=replace(cases['mm44'],ry=0),
    rake=replace(cases['mm44'],teeth=6,relief=1.8))

# Keep the plane of each tread fixed in space when testing the open slot.
rise5=replace(free,ry=2.7,rz=2.7,teeth=4,rise=5,gap=-2.8,relief=3.6,stagger=.5,hz=17)
for width in (1.2,2.8,4.4,6.,7.2):
    cases[f'raise{round(10*width)}']=replace(rise5,gap=-width,datum_offset=.85*(width-2.8)/2)
cases.update(raise_lock=replace(rise5,hz=0,ry=0,rz=0),
    raise_slow=replace(rise5,hz=6),raise_mid=replace(rise5,hz=14),raise_flip=replace(rise5,relief=-3.6),
    raise_smooth=replace(rise5,teeth=1,relief=0,stagger=0),raise_straight=replace(rise5,stagger=0),
    raise_reverse=replace(rise5,ry=-2.7),raise_up=replace(rise5,ry=0),
    raise_full=replace(rise5,rise=11),raise_wide=replace(rise5,roof=13))

# The three mouths match each standard insert. Both retain a 2.8 mm gap at the bottom.
for tag,model in [('vfast',rise5),('vslow',cases['mm28'])]:
    for n in (3,8,15):
        cases[f'{tag}{n}']=replace(model,bank=1.,margin=n/10)
        cases[f'{tag}wall{n}']=replace(model,bank=1.,margin=n/10,shoulder=2.4)
    cases[f'{tag}lock']=replace(cases[f'{tag}wall8'],hz=0,ry=0,rz=0)
    cases[f'{tag}wide']=replace(model,bank=1.)
cases['fixed_flush15']=replace(cases['vslow15'],hz=0,ry=0,rz=0)

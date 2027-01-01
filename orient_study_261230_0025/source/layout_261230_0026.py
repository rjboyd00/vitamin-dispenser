"""Dimensions in mm. A single drum and guide pair per size class, independent of the fill."""
from orient_261229_2332 import panel
from tilt_261229_2330 import config
from fixture_261229_2305 import Fixture
from math import sqrt,asin,pi,sin,cos
import numpy as np

# Along shaft, floor width, center depth, cover gap, nominal piece diameter
SIZES={'H19':(19.65,7.65,7.25,20.25,6.90),
       'H22':(22.95,8.70,8.15,23.55,7.60),
       'H24':(24.75,9.60,9.05,25.35,8.50),
       'G25':(26.30,9.60,9.20,26.90,8.50)}
PROFILES=panel()
PROFILES['size00']=dict(pill='size00',label='Earlier 23.4 mm model',shape='capsule',length=23.4,diameter=8.56,thickness=8.56,mass=.8)
SETS={'H19':['jp36','jp33','jp37'],'H22':['BA1','BB1','BC1','BD1','BF1','BH1','BL1','jp38','DS9'],
      'H24':['BE1','BG1','BI1','BJ1','BK1','size00'],'G25':['oil']}
CHUTES=['direct','shelf','track','ledge','relief']
CAVITIES=['standard','cradle','scoop']
def design(p,way,cut,motion='fixed',stock=16,**opts):
    key=next(k for k,v in SETS.items() if p in v)
    y,x,d,g,diam=SIZES[key]
    c=config(PROFILES[p],key,(y,x,d,g),0,'shelf' if way=='shelf' else 'direct',stock)
    c.update(name='.'.join([way,cut,motion]),chute=way,cavity=cut,motion=motion)
    # The lesser X and greater X sidewalls bound the passage at each Z.
    w=(diam+1.25)/2
    if way=='track':
        c.update(left=[[-w,0],[-w,37],[-16,52]],right=[[w,0],[w,37],[16,52]])
    elif way=='ledge':
        # Offset the channel above the drum. The bend makes a crosswise fall harder.
        c.update(left=[[-w,0],[-w,25],[-w-6.4,36],[-w-6.4,41],[-17,52]],
                 right=[[w,0],[w,25],[w-4.,36],[w-4.,41],[15,52]])
    elif way=='relief':
        # Narrow upstream and release the piece into a wider space above the closing edge.
        c.update(left=[[-8.2,0],[-8.2,24],[-w,30],[-w,37],[-17,52]],
                 right=[[5.7,0],[5.7,25],[w,30],[w,37],[15,52]])
    else: assert way in ('direct','shelf')
    h=c['seat'];r=c['r'];f=c['flare_z']
    if cut=='standard': a=[[-r,h],[-r,f],[-r-.85,23]];b=[[r,h],[r,f],[r+.85,23]]
    elif cut=='cradle':
        # Two 45 degree lower chamfers and a slightly wider opening. Flat center for support.
        j=round(.17*diam,3)
        a=[[-r+j,h],[-r,h+j],[-r,f],[-r-1.55,23]]
        b=[[r-j,h],[r,h+j],[r,f],[r+1.55,23]]
    elif cut=='scoop':
        # At top, positive rotation moves the pocket to +X. Ramp up the trailing (-X) wall.
        a=[[-r,h],[-r,h+2.4],[-r-3.4,23]]
        b=[[r,h],[r,f],[r+.55,23]]
    else:raise ValueError(cut)
    c.update(cut=a[::-1]+b,flanks=[a,b])
    c.update(opts)
    return c

class Wheel(Fixture):
    def drive(self):
        c=self.c
        start=len(self.g)
        if c['cavity']=='standard':
            super().drive()
        else:
            half=c['span']/2; length=c['body_width']; h=c['seat']
            self.g.append('<body name="wheel"><joint type="hinge" axis="0 1 0"/><inertial pos="0 0 0" mass="50" diaginertia="9700 11500 9700"/>')
            self.prism([(22*cos(t),22*sin(t)) for t in np.linspace(pi-asin(h/22),2*pi+asin(h/22),65)],-half,half)
            for k,side in zip([-1,1],c['flanks']):
                for (x,z),(x1,z1) in zip(side,side[1:]):
                    slope=(x1-x)/(z1-z)
                    b=x-slope*z
                    assert x*x+z*z<484
                    top=(-b*slope+sqrt(484*(1+slope*slope)-b*b))/(1+slope*slope)
                    assert top>z
                    end=min(z1,top)
                    outer=[(k*sqrt(484-t*t),t) for t in np.linspace(z,end,11)]
                    self.prism([(x,z),(slope*end+b,end),*outer],-half,half)
                self.g.append(f'<geom type="cylinder" size="22 {(length-c["span"])/4}" pos="0 {k*(length+c["span"])/4} 0" euler="1.570796327 0 0"/>')
            self.g.append('</body><body name="arm" gravcomp="1"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="4" diaginertia="900 900 900"/>')
            self.g.append('<body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body></body>')
        if self.sliding:
            additions=''.join(f'<joint name="{name}" type="slide" axis="{axis}"/>' for name,axis in self.axes)
            self.g[start]=self.g[start].replace('<joint type="hinge"',additions+'<joint type="hinge"',1)

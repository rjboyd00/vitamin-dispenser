"""Bottle, four rigid pill approximations, and interchangeable pocket and guide geometry."""
from mechanics_261229_1643 import Mechanics, ROOT, mj, np
from axial_261229_1826 import TIMED
from math import sqrt, sin, cos, pi, asin, hypot

PILLS={
 'long':dict(shape='capsule',length=23.4,diameter=8.56,mass=.8,fill=25),
 'short':dict(shape='capsule',length=11.,diameter=7.8,mass=.46,fill=69),
 'oval':dict(shape='ellipsoid',length=18.,diameter=10.,thickness=7.,mass=.70,fill=50),
 'disc':dict(shape='round',length=6.5,diameter=11.2,mass=.75,fill=47)}
# Axial length, half width, floor height, straight-wall limit, flare at z=23, flat floor.
SLOTS={'long':(24.6,4.84,13.08,19.4,1.1,False),
       'short':(12.5,4.45,13.65,19.6,1.25,False),
       'oval':(19.6,5.55,13.95,19.4,1.15,True),
       'disc':(12.6,6.12,14.35,19.3,1.05,True)}
ARMS=['reference','pocket','rails','open','offset']
def design(pill,arm,step=.00025,**extra):
    assert pill in PILLS and arm in ARMS
    c=dict(TIMED,**PILLS[pill])
    c.update(pill=pill,name=arm,step=step,iterations=50,span=24.6,flat=False,guide=False,lane=25.4)
    if arm!='reference':
        span,r,seat,f,a,flat=SLOTS[pill]
        c.update(span=span,r=r,seat=seat,flare_z=f,flare=a,flat=flat)
    if arm in ['rails','open','offset']:
        c.update(guide=True,lane=min(24.65,c['span']+.4))
    if arm in ['open','offset']:
        w=c['r']+.85
        c.update(left=[[-w,0],[-w,23],[-18,37],[-21.5,52]],
                 right=[[w,0],[w,23],[18,37],[21.5,52]])
        if arm=='offset':
            c.update(left=[[-w-2,0],[-w-2,22.4],[-19,31],[-21.5,52]],
                     right=[[w,0],[w,31],[.5,36],[.5,38],[17,52]])
    c.update(extra)
    assert c['paddle'] is None and c['shape'] in ['round','capsule','ellipsoid']
    return c

class Bottle(Mechanics):
    """Pack against a shutter with non-overlapping bounding spheres at release."""
    def __init__(self,cfg):
        super().__init__(cfg,cfg['fill'],True)
        self.m.opt.iterations=cfg['iterations']
    def pack(self,seed):
        rng=np.random.default_rng(seed)
        c=self.c
        dia=hypot(c['diameter'],c['length']) if c['shape']=='round' else max(c['length'],c['diameter'],c.get('thickness',0))
        self.q[:,2]=80+dia*.6+np.arange(self.count)*(dia+.5)
        self.q[:,:2]=rng.uniform(-1,1,(self.count,2))*(19.8-dia*.52)/sqrt(2)
        q=rng.normal(size=(self.count,4))
        self.q[:,3:]=q/np.linalg.norm(q,axis=1)[:,None]
        mj.mj_forward(self.m,self.d)
        assert self.d.ncon==0
        mj.mj_step(self.m,self.d,nstep=round(max(.76,.38+sqrt(2*(self.count*dia)/9810))/c['step']))
        mj.mj_forward(self.m,self.d)
        keep=self.q[:,2]+self.extent()<107.9
        assert not self.d.warning.number.any() and keep.sum()>=5
        return self.q[keep].copy()

class Fixture(Mechanics):
    sliding=False
    def __init__(self,cfg,n):
        super().__init__(cfg,n)
        self.m.opt.iterations=cfg['iterations']
        assert self.m.body('wheel').id==1 and self.m.body('p0').id==4
    def funnel(self):
        super().funnel()
        if self.c['guide']:
            # Plates slope toward the shaft center and stop clear of the OD.
            y=self.c['lane']/2
            for k in [-1,1]:
                self.hull([(x,k*u,z) for x in (-25,25) for u,z in [(y,22.6),(y,26),(12.7,45),(13.3,45),(13.3,22.6)]])
    def prism(self,poly,a=-12.7,b=12.7):
        if a==-12.3 and b==12.3:a,b=-self.c['span']/2,self.c['span']/2
        super().prism(poly,a,b)
    def drive(self):
        if not self.c['flat']:
            super().drive()
            return
        # Use the inherited structure and end collars, replacing just the U cross-section.
        c=self.c
        x=c['r'];h=c['seat'];f=c['flare_z'];slope=c['flare']/(23-f)
        off=x-slope*f
        top=(-off*slope+sqrt(22**2*(1+slope**2)-off**2))/(1+slope**2)
        assert h<f<top
        self.g.append('<body name="wheel"><joint type="hinge" axis="0 1 0"/><inertial pos="0 0 0" mass="50" diaginertia="9700 11500 9700"/>')
        self.prism([(22*cos(t),22*sin(t)) for t in np.linspace(pi-asin(h/22),2*pi+asin(h/22),55)],-12.3,12.3)
        for k in (-1,1):
            for low,high,start,end in [(h,f,x,x),(f,top,x,off+slope*top)]:
                outer=[(k*sqrt(max(0,484-z*z)),z) for z in np.linspace(low,high,9)]
                self.prism([(k*start,low),(k*end,high),*outer],-12.3,12.3)
        span=c['span']
        assert span<24.6
        for k in (-1,1):
            self.g.append(f'<geom type="cylinder" size="22 {(24.6-span)/4}" pos="0 {k*(24.6+span)/4} 0" euler="1.570796327 0 0"/>')
        self.g.append('</body><body name="arm" gravcomp="1"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="4" diaginertia="900 900 900"/>')
        self.g.append('<body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body></body>')

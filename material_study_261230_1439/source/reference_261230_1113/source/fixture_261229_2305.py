"""Common 29.6 mm wide drum. Only the groove and optional guide change."""
from profiles_261229_2304 import model,vertices,ROOT,np,DATA,MODES
from contact_261229_2305 import Mechanics,mj
from math import cos,sin,sqrt,pi,asin

class Bottle(Mechanics):
    def __init__(self,c):
        super().__init__(c,c['fill'],True)
    def pack(self,seed):
        rng=np.random.default_rng(seed)
        d=2*np.linalg.norm(vertices(self.c),axis=1).max()
        self.q[:,2]=80+d*.6+np.arange(self.count)*(d+.5)
        self.q[:,:2]=rng.uniform(-1,1,(self.count,2))*(19.8-d*.52)/sqrt(2)
        q=rng.normal(size=(self.count,4))
        self.q[:,3:]=q/np.linalg.norm(q,axis=1)[:,None]
        mj.mj_forward(self.m,self.d)
        assert self.d.ncon==0
        duration=max(.76,.38+sqrt(2*(self.count*d)/9810))
        mj.mj_step(self.m,self.d,nstep=round(duration/self.c['step']))
        mj.mj_forward(self.m,self.d)
        zaxes=self.d.xmat[-self.count:].reshape(-1,3,3)[:,2,:]
        top=self.q[:,2]+(zaxes@vertices(self.c).T).max(axis=1)
        keep=top<107.9
        assert not self.d.warning.number.any() and keep.sum()>=5
        return self.q[keep].copy()

class Fixture(Mechanics):
    sliding=False
    def funnel(self):
        super().funnel()
        if self.c.get('sealed'):
            # Close the two exposed shoulders beside the 28 mm bottle neck.
            for k in (-1,1):
                self.box(22.5*k,0,54,8.5,15.2,2)
        if self.c['guide']:
            w=self.c['lane']/2
            low,high=self.c.get('taper',[26,45])
            for k in (-1,1):
                self.hull([(x,k*y,z) for x in (-25,25) for y,z in [(w,22.6),(w,low),(15.2,high),(15.8,high),(15.8,22.6)]])
    def drive(self):
        c=self.c
        width=c['body_width']; half=c['span']/2
        r=c['r'];h=c['seat'];f=c['flare_z'];slope=c['flare']/(23-f)
        off=r-slope*f
        top=(-off*slope+sqrt(484*(1+slope**2)-off**2))/(1+slope**2)
        assert h<f<top
        offset=c.get('offset_y',0.)
        assert abs(offset)<=(c['gap']-width)/2+1e-9
        self.g.append(f'<body name="wheel" pos="0 {offset} 0"><joint type="hinge" axis="0 1 0"/><inertial pos="0 0 0" mass="50" diaginertia="9700 11500 9700"/>')
        self.prism([(22*cos(t),22*sin(t)) for t in np.linspace(pi-asin(h/22),2*pi+asin(h/22),65)],-half,half)
        for k in (-1,1):
            for low,high,start,end in [(h,f,r,r),(f,top,r,off+slope*top)]:
                outer=[(k*sqrt(484-z*z),z) for z in np.linspace(low,high,11)]
                self.prism([(k*start,low),(k*end,high),*outer],-half,half)
            self.g.append(f'<geom type="cylinder" size="22 {(width-c["span"])/4}" pos="0 {k*(width+c["span"])/4} 0" euler="1.570796327 0 0"/>')
        self.g.append('</body><body name="arm" gravcomp="1"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="4" diaginertia="900 900 900"/>')
        self.g.append('<body name="pin" gravcomp="1"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body></body>')

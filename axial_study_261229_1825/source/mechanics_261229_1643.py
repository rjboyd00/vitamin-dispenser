"""Gravity-fed drum experiment. Dimensions and coordinates in mm, mass g, time s."""
import numpy as np
from math import sqrt, sin, cos, pi, atan2, acos, asin
import json, time, argparse, sys
from pathlib import Path
import mujoco as mj
from functools import lru_cache

ROOT=Path(__file__).resolve().parents[1]
BASE=dict(name="original",left=[[-5.1,0],[-5.1,26],[-21.5,52]],
           right=[[5.1,0],[5.1,26],[21.5,52]],
           paddle=[[-10.5,41],[-7.1,41],[-7.1,43.8],[-10.5,45]],paddle_y=-6.5,
           r=4.65,seat=13.04,flare_z=20,flare=1.3,
           shape='capsule',length=23.4,diameter=8.56,mass=0.8,
           mu=.3,step=.0005,torque=.012,omega=4.2)
def vec(x):
    return ' '.join(f'{v:.8g}' for v in x)

class Mechanics:
    def __init__(self, cfg, count, loading=False):
        self.c=cfg
        self.g=[]
        self.assets=[]
        self.loading=loading
        self.funnel()
        if not loading:
            self.drive()
        s=cfg['step']
        self.first_pill=0 if loading else 3
        for i in range(count):
            r=cfg['diameter']/2
            if cfg['shape']=='capsule':
                form=f'type="capsule" size="{r} {(cfg["length"]-2*r)/2}"'
            elif cfg['shape']=='round':
                form=f'type="cylinder" size="{r} {cfg["length"]/2}"'
            else:
                form=f'type="ellipsoid" size="{r} {cfg["thickness"]/2} {cfg["length"]/2}"'
            self.g.append(f'<body name="p{i}" pos="0 0 {120+30*i}"><freejoint/><geom name="p{i}" {form} mass="{cfg["mass"]}" contype="1" conaffinity="3"/></body>')
        link=''
        if not loading and cfg['paddle']:
            link='<equality><connect body1="wheel" body2="pin" anchor="2.59807621 0 1.5" solref=".0012 1" solimp=".995 .995 .01"/></equality>'
        self.xml=f"""<mujoco><compiler angle="radian" inertiafromgeom="auto"/>
        <option timestep="{s}" gravity="0 0 -9810" integrator="implicitfast" solver="Newton" cone="elliptic" iterations="12" tolerance="1e-7" impratio="3" jacobian="sparse" ccd_tolerance="0.00001"/>
        <default><geom contype="2" conaffinity="1" condim="3" friction="{cfg['mu']} 0 0" solref="0.0015 1" solimp=".93 .98 .1"/></default>
        <asset>{''.join(self.assets)}</asset><worldbody>{''.join(self.g)}</worldbody>{link}</mujoco>"""
        if not loading and not cfg['paddle']:
            self.xml=self.xml.replace('<body name="arm">','<body name="arm" gravcomp="1">').replace('<body name="pin">','<body name="pin" gravcomp="1">')
        self.m=mj.MjModel.from_xml_string(self.xml)
        self.d=mj.MjData(self.m)
        self.q=self.d.qpos[-7*count:].reshape(-1,7)
        self.pill_geom=self.m.ngeom-count
        self.count=count
    def box(self,x,y,z,dx,dy,dz,rotation=0,tilt=0):
        self.g.append(f'<geom type="box" pos="{vec([x,y,z])}" size="{vec([dx,dy,dz])}" euler="{rotation} {tilt} 0"/>')
    def hull(self,verts):
        name=f'h{len(self.assets)}'
        self.assets.append(f'<mesh name="{name}" vertex="{vec(np.asarray(verts).ravel())}"/>')
        self.g.append(f'<geom type="mesh" mesh="{name}"/>')
    def prism(self, poly, a=-12.7,b=12.7):
        self.hull([(x,y,z) for x,z in poly for y in (a,b)])
    def funnel(self):
        # Tangent regular polygons approximate circular bottle, throat, and drum bore.
        c=self.c
        n=16
        for i in range(n):
            th=2*pi*i/n
            for r0,z0,r1,z1 in [(14,52,14,74),(14,74,20,80),(20,80,20,2600 if self.loading else 108)]:
                if r0==r1:
                    self.g.append(f'<geom type="box" pos="{vec([(r0+1)*cos(th),(r0+1)*sin(th),(z0+z1)*.5])}" size="1 {r0*np.tan(pi/n)+.1} {(z1-z0)*.5}" euler="0 0 {th}"/>')
                else:
                    self.hull([((r+j)*cos(th)-t*sin(th),(r+j)*sin(th)+t*cos(th),z)
                                for r,z in [(r0,z0),(r1,z1)] for j in (0,2) for t in [-4.1,4.1]])
        for k in (-1,1):
            self.box(0, k*14.9,54,20,3,2)
        if self.loading:
            self.box(0,0,50,26,26,2)
            return
        self.box(0,0,110,27,27,2)
        for k in (-1,1):
            self.box(0,14.7*k,10.5,31,2,41.5)
            points=c['left' if k<0 else 'right']
            # Clip the bottom edge of each constant-width throat to the bearing bore.
            x0=abs(points[0][0])
            z0=sqrt(22.5**2-x0**2)
            assert points[1][1]>=z0
            for (x,z),(u,w) in zip([(k*x0,z0)]+points[1:-1],points[1:]):
                if w>z+1e-6:
                    self.prism([(x,z),(u,w),(k*31,w),(k*31,z)])
            a,b=-acos(7/22.5),acos(x0/22.5)
            for t,f in zip(np.linspace(a,b,22)[:-1],np.linspace(a,b,22)[1:]):
                p=[(k*22.5*cos(j),22.5*sin(j)) for j in [t,f]]
                self.prism([*p,(k*31,p[1][1]),(k*31,p[0][1])])
            self.box(k*19,0,(-31+22.5*sin(a))*.5,12,12.7,(31+22.5*sin(a))*.5)
        self.box(0,0,-54,70,70,2)
    def drive(self):
        c=self.c
        self.g.append('<body name="wheel"><joint type="hinge" axis="0 1 0"/><inertial pos="0 0 0" mass="50" diaginertia="9700 11500 9700"/>')
        r=c['r']; z=c['seat']+r; f=c['flare_z']; slope=c['flare']/(23-f)
        assert z<=f and f<=sqrt(22**2-r**2)
        root=(r-slope*f)
        top=(-root*slope+sqrt(22**2*(1+slope**2)-root**2))/(1+slope**2)
        self.prism([(22*cos(t),22*sin(t)) for t in np.linspace(pi-asin(c['seat']/22),2*pi+asin(c['seat']/22),55)],-12.3,12.3)
        for k in (-1,1):
            pts=[(r*sin(a),z-r*cos(a)) for a in np.linspace(0,pi/2,8)]+[(r,f),(r+slope*(top-f),top)]
            for (x,u),(y,v) in zip(pts,pts[1:]):
                if u+1e-5>=v: continue
                outer=[(k*sqrt(484-w*w),w) for w in np.linspace(u,v,max(3,int((asin(v/22)-asin(u/22))*18)+2))]
                self.prism([(k*x,u),(k*y,v),*outer],-12.3,12.3)
        span=c.get('span',24.6)
        if span<24.6:
            for sign in [-1,1]:
                self.g.append(f'<geom type="cylinder" size="22 {(24.6-span)/4}" pos="0 {sign*(24.6+span)/4} 0" euler="1.570796327 0 0"/>')
        self.g.append('</body><body name="arm"><joint type="slide" axis="0 0 1"/><inertial pos="0 0 0" mass="4" diaginertia="900 900 900"/>')
        if c['paddle']:self.prism(c['paddle'],c['paddle_y'],12.7)
        self.g.append('<body name="pin"><joint type="slide" axis="1 0 0"/><inertial pos="0 0 0" mass=".1" diaginertia="1 1 1"/></body></body>')
    def extent(self):
        c=self.c
        axis=self.d.xmat[-self.count:].reshape(-1,3,3)[:,2,:]
        r=c['diameter']/2
        h=c['length']/2
        if c['shape']=='capsule':return r+(h-r)*np.abs(axis[:,2])
        if c['shape']=='round':return h*np.abs(axis[:,2])+r*np.sqrt(np.maximum(0,1-axis[:,2]**2))
        return np.linalg.norm(axis*[r,c['thickness']/2,h],axis=1)
    def pack(self,seed):
        # Gravity fill against a temporary shutter located just below the neck.
        rng=np.random.default_rng(seed)
        c=self.c
        dia=max(c['diameter'],c['length'])
        self.q[:,2]=80+dia*.6+np.arange(self.count)*(dia+.5)
        self.q[:,:2]=rng.uniform(-1,1,(self.count,2))*(19.8-dia*.52)/sqrt(2)
        q=rng.normal(size=(self.count,4)); self.q[:,3:]=q/np.linalg.norm(q,axis=1)[:,None]
        mj.mj_step(self.m,self.d,nstep=round(max(.76, .38+sqrt(2*(self.count*dia)/9810))/c['step']))
        mj.mj_forward(self.m,self.d)
        keep=(self.q[:,2]+self.extent()<107.9)
        assert not self.d.warning.number.any()
        return self.q[keep].copy()

def load(cfg,seed):
    n=cfg.get('fill',25 if cfg['shape']=='capsule' and cfg['length']>20 else 38)
    tube=Mechanics(cfg,n,True)
    start=tube.pack(seed)
    return start

if __name__=='__main__':
    t=time.time()
    init=load(BASE,1)
    print('pack',time.time()-t,init.shape,init[:,2],flush=True)
    sim=Mechanics(BASE,len(init))
    sim.q[:]=init
    t=time.time()
    for j in range(5):
        mj.mj_step(sim.m,sim.d,nstep=200)
        print('t',round(sim.d.time,2),round(time.time()-t,3),sim.d.ncon,sim.d.qpos[:3],sim.q[:,2].min(),sim.d.contact.dist.min(),flush=True)

"""Gravity-fed drum experiment. Dimensions and coordinates in mm, mass g, time s."""
import numpy as np
from math import sqrt, sin, cos, pi, atan2, acos, asin
import json, time, argparse, sys
from pathlib import Path
import mujoco as mj
from profiles_261229_2304 import vertices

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
        points=vec(vertices(cfg).ravel())
        self.assets.append(f'<mesh name="tablet" vertex="{points}"/>')
        for i in range(count):
            form='type="mesh" mesh="tablet"'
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
        self.m.opt.iterations=cfg['iterations']
        self.m.opt.ccd_iterations=cfg['ccd']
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
    def prism(self, poly, a=-15.2,b=15.2):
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
            self.box(0,17.2*k,10.5,31,2,41.5)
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
            self.box(k*19,0,(-31+22.5*sin(a))*.5,12,15.2,(31+22.5*sin(a))*.5)
        self.box(0,0,-54,70,70,2)

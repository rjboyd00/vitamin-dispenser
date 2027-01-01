"""Replay matched rigid tablet traces at one quarter speed by default.

Pills are convex hulls of profiles_261229_2304.vertices, transformed directly
by each body's saved orientation and center. The two cutaways remove the
nearest housing faces so that the bodies are visible. The side view slices
the drum at X=0. Drum and bottle arcs are drawn smooth over physics facets.
Colors distinguish simulated shapes. These illustrations omit imprints,
scores, seams, and manufacturing variation.

Python 3.11, NumPy, SciPy, Numba, Shapely 2.1+, Pillow, OpenCV, and FFmpeg.
Run from the study root with paired traces as positional arguments. Pass
--frame with one simulation time in seconds per pair to export stills, and
--stills-only to skip video output. The first run in a pair appears at left.

Example commands for the supplied traces, in a shell with brace expansion
python source/product_replay_261229_2307.py results/demo_261229_2306/{far10_{common,guided},zetia_{common,guided},zoloft_{common,edge},adderall_{common,rotor}}_*.npz --frame 1.32 1.32 1.32 1.32 --speed 0.5 --group tablets
python source/product_replay_261229_2307.py results/demo_261229_2306/{multi,oil}_{common,guided}_*.npz --frame 1.32 1.32 --speed 0.5 --group supplements
"""
from scipy.spatial import ConvexHull
from profiles_261229_2304 import vertices
import csv
import argparse
import json
import math
import subprocess
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import shapely as sh
from numba import njit
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)
ROOT=Path(__file__).resolve().parent.parent
S=2
PW,PH=342,636
SW,SH=326,392
W,H=1488,980
NAVY='#123345'
MUTED='#436070'
TEAL='#006A65'
WARM='#A33F24'
BG=(238,242,242)


@njit
def raster(triangles, colors, stripes, depth, image, section=False):
    """Triangle fill with a depth test in the orthographic image plane."""
    h,w=depth.shape
    for n in range(len(triangles)):
        t=triangles[n]
        xa,ya,za=t[0]
        xb,yb,zb=t[1]
        xc,yc,zc=t[2]
        u=xb-xa
        v=yb-ya
        p=xc-xa
        q=yc-ya
        det=u*q-v*p
        if abs(det)<1e-8:
            continue
        for y in range(max(0,math.ceil(min(ya,yb,yc))),min(h,math.floor(max(ya,yb,yc))+1)):
            for x in range(max(0,math.ceil(min(xa,xb,xc))),min(w,math.floor(max(xa,xb,xc))+1)):
                b=((x-xa)*q-(y-ya)*p)/det
                c=((y-ya)*u-(x-xa)*v)/det
                if b<-.0001 or c<-.0001 or b+c>1.0001:
                    continue
                z=za+b*(zb-za)+c*(zc-za)
                if z<=depth[y,x] or (section and z>0):
                    continue
                depth[y,x]=z
                val=1.025-.055*y/h-.09*((x+y)%(9*S)<S and stripes[n])
                for k in range(3):
                    image[y,x,k]=min(255,colors[n,k]*val)


@njit
def edge_shadow(depth,image):
    """Short-range ambient occlusion around the intersections visible in this view."""
    h,w=depth.shape
    for y in range(6*S,h-6*S):
        for x in range(6*S,w-6*S):
            here=depth[y,x]
            if here<=-10000:
                continue
            occlusion=0.
            for radius in (S,3*S,6*S):
                n=0
                for dx,dy in ((0,-1),(0,1),(1,0),(-1,0)):
                    if depth[y+dy*radius,x+dx*radius]-here>radius*1.3:
                        n+=1
                occlusion+=(n/max(radius/S,1.))*.115
            f=max(.55,1.-occlusion)
            for k in range(3):
                image[y,x,k]=image[y,x,k]*f



@njit
def pill_facets(location, rotation, shell, triangles, normals, smooth, color, depth, rgb):
    """Orthographic Z-buffer. Keep native polygons and soften normals for lighting."""
    h,w=depth.shape
    coords=np.empty((len(shell),3))
    lit=np.empty((len(shell),3))
    for i in range(len(location)):
        R=rotation[i]
        for j in range(len(shell)):
            for k in range(3):
                coords[j,k]=location[i,k]+sum3(R[k],shell[j])
                lit[j,k]=sum3(R[k],smooth[j])
        for j in range(len(triangles)):
            nx=sum3(R[0],normals[j])
            ny=sum3(R[1],normals[j])
            nz=sum3(R[2],normals[j])
            if nz<=0:
                continue
            a,b,c=triangles[j]
            ax,ay,az=coords[a]
            bx,by,bz=coords[b]
            cx,cy,cz=coords[c]
            dx,dy=bx-ax,by-ay
            ex,ey=cx-ax,cy-ay
            det=dx*ey-ex*dy
            if abs(det)<1.e-10:continue
            x0=max(0,math.ceil(min(ax,bx,cx)))
            x1=min(w,math.floor(max(ax,bx,cx))+1)
            y0=max(0,math.ceil(min(ay,by,cy)))
            y1=min(h,math.floor(max(ay,by,cy))+1)
            for y in range(y0,y1):
                py=y-ay
                for x in range(x0,x1):
                    px=x-ax
                    v=(px*ey-py*ex)/det
                    u=(py*dx-px*dy)/det
                    t=1.-u-v
                    if u<-.0001 or v<-.0001 or t<-.0001:continue
                    z=t*az+v*bz+u*cz
                    if z<=depth[y,x]:continue
                    depth[y,x]=z
                    qx=.24*nx+.76*(t*lit[a,0]+v*lit[b,0]+u*lit[c,0])
                    qy=.24*ny+.76*(t*lit[a,1]+v*lit[b,1]+u*lit[c,1])
                    qz=.24*nz+.76*(t*lit[a,2]+v*lit[b,2]+u*lit[c,2])
                    mag=math.sqrt(qx*qx+qy*qy+qz*qz)
                    d=max(0.,(-.39*qx-.66*qy+.642*qz)/mag)
                    spec=max(0.,(-.21*qx-.36*qy+.907*qz)/mag)**26
                    f=.59+.34*d+.085*qz/mag
                    for k in range(3):
                        rgb[y,x,k]=min(255.,color[k]*f+42*spec)


@njit
def sum3(x,y):
    return x[0]*y[0]+x[1]*y[1]+x[2]*y[2]


@lru_cache(None)
def geometry_for_pill(shape,L,D,T):
    shell=vertices(dict(shape=shape,length=L,diameter=D,thickness=T))
    hull=ConvexHull(shell)
    faces=hull.simplices
    normals=hull.equations[:,:3].copy()
    # Angle weighting makes triangulation diagonals invisible on planar faces.
    vertex_normals=np.zeros_like(shell)
    for f,n in zip(faces,normals):
        for j,p in enumerate(f):
            u,v=shell[f[(j+1)%3]]-shell[p],shell[f[(j+2)%3]]-shell[p]
            theta=math.atan2(np.linalg.norm(np.cross(u,v)),u@v)
            vertex_normals[p]+=theta*n
    vertex_normals/=np.maximum(1.e-9,np.linalg.norm(vertex_normals,axis=1)[:,None])
    return shell,faces,normals,vertex_normals


def draw_pills(camera,pos,rot,depth,image):
    c=camera.cfg
    use=(pos[:,2]>-55)&(pos[:,2]<camera.zmax)
    points=pos[use]@(camera.R.T*camera.scale)+camera.center[None,:]
    rmat=camera.R@rot[use]
    shell,faces,normals,smooth=geometry_for_pill(c['shape'],c['length'],c['diameter'],c['thickness'])
    color={'far10':(255,209,79),'far5':(255,211,90),'zetia':(254,239,207),
           'zoloft':(127,188,255),'adderall':(163,200,255),'multi':(247,153,96),
           'd3':(255,191,69),'oil':(244,162,73)}.get(c['pill'],(248,173,98))
    pill_facets(points,rmat,shell*camera.scale,faces,normals,smooth,color,depth,image)


class Geometry:
    def __init__(self):
        self.shapes=[]
        self.colors=[]
        self.stripe=[]

    def add(self, tri, color, stripe=False, light=False):
        tri=np.array(tri, np.float64).reshape(-1,3,3)
        n=len(tri)
        c=np.tile(np.array(color,float),(n,1))
        if light:
            normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1,keepdims=True))
            normal[normal[:,1]>0]*=-1
            c*=np.clip(.67+.29*(normal@np.array([-.42,-.54,.73])),.5,1.0)[:,None]
        self.shapes.extend(tri.copy())
        self.colors.extend(c)
        self.stripe.extend([stripe]*n)

    def extrude(self, polygon, y1, y2, color, stripe=False, back=False):
        if polygon.geom_type=='MultiPolygon':
            for piece in polygon.geoms:
                self.extrude(piece,y1,y2,color,stripe,back)
            return
        triangles=sh.constrained_delaunay_triangles(polygon)
        coords=sh.get_coordinates(triangles).reshape(-1,4,2)[:,:3,:]
        lids=np.empty((len(coords),3,3))
        lids[:,:,0]=coords[:,:,0]
        lids[:,:,2]=coords[:,:,1]
        lids[:,:,1]=y1
        self.add(lids,color,stripe)
        if back:
            lids[:,:,1]=y2
            self.add(lids,np.array(color)*.8)
        for ring in (polygon.exterior,*polygon.interiors):
            path=np.array(ring.coords)
            front=np.column_stack([path[:,0],np.full(len(path),y1),path[:,1]])
            rear=front.copy()
            rear[:,1]=y2
            self.add(np.stack([front[1:],front[:-1],rear[1:]],axis=1),color,light=True)
            self.add(np.stack([rear[1:],rear[:-1],front[:-1]],axis=1),color,light=True)

    def bottle(self, ceiling):
        t=np.linspace(0,np.pi,41)
        points=[(14,52),(14,74),(20,80),(20,ceiling),(0,ceiling)]
        for ((r0,z0),(r1,z1)) in zip(points,points[1:]):
            edge=lambda r,z: np.column_stack([r*np.cos(t),r*np.sin(t),np.full(len(t),z)])
            a,b=edge(r0,z0),edge(r1,z1)
            self.add(np.stack([a[1:],a[:-1],b[1:]],axis=1),(95,130,150),light=True)
            self.add(np.stack([b[1:],b[:-1],a[:-1]],axis=1),(95,130,150),light=True)
        outer=[(16,56),(16,73),(22,79),(22,ceiling+2),(-22,ceiling+2),(-22,79),
               (-16,73),(-16,56),(-14,56),(-14,74),(-20,80),(-20,ceiling),(20,ceiling),
               (20,80),(14,74),(14,56)]
        self.extrude(sh.Polygon(outer),-.2,.2,(144,181,195))

    def arrays(self):
        return np.array(self.shapes),np.array(self.colors),np.array(self.stripe)


def frame_geometry(cfg, ceiling):
    geo=Geometry()
    steel=(187,207,212)
    geo.bottle(ceiling)
    geo.extrude(sh.box(-32,-31,32,52),15.2,17.5,(81,106,118))
    circle=sh.Point(0,0).buffer(22.5,quad_segs=64)
    for sign,path in [(-1,cfg['left']),(1,cfg['right'])]:
        wall=sh.Polygon([*path,(32*sign,52),(33*sign,51),(33*sign,-26),
                         (28*sign,-31),(7*sign,-31),(7*sign,-8),(path[0][0],-8)])-circle
        for z in (-17,17,37):
            hole=sh.Point(26*sign,z).buffer(1.8)
            wall=wall-hole
            geo.extrude(sh.Point(26*sign,z).buffer(1.35),-8,15.2,(105,133,146))
        geo.extrude(wall,-8.5,15.2,steel,True)
        geo.extrude(sh.Polygon([(14*sign,52),(32*sign,52),(32*sign,56),
                               (19.6*sign,56),(19.6*sign,71),(16*sign,71),
                               (16*sign,56),(14*sign,56)]),-.5,7,(77,108,129),True)
    return geo.arrays()


def drum_geometry(cfg,profile=False,polygon_only=False):
    geo=Geometry()
    r=cfg['r']
    z0=cfg['seat']+r
    hi=cfg['flare_z']
    w=r+cfg['flare']
    floor=cfg['seat']
    if cfg['flat']:
        groove=sh.Polygon([(-r,floor),(r,floor),(r,hi),(w,23),(-w,23),(-r,hi)])
    else:
        mouth=sh.Polygon([(-r,z0),(r,z0),(r,hi),(w,23),(-w,23),(-r,hi)])
        groove=sh.Point(0,z0).buffer(r,quad_segs=24).union(mouth)
    drum=sh.Point(0,0).buffer(22,quad_segs=64)-groove
    shaft=sh.Point(0,0).buffer(5.7,quad_segs=24)&sh.box(-6,-6,6,4.4)
    if polygon_only:
        return drum
    half=cfg['span']/2
    if profile:
        geo.extrude(drum, -half, half,(25,168,153),back=True)
        return geo.arrays()
    # Show a front section just inside the near end of the slot.
    front=max(-8.3,-half+.3)
    geo.extrude(drum-shaft,front,half,(18,162,148),True)
    if half<14.8:
        geo.extrude(sh.Point(0,0).buffer(22,quad_segs=64),half,14.8,(24,96,103))
    geo.extrude(shaft,front-.1,14.9,(13,90,91))
    mark=sh.Polygon([(-1.8,6.9),(1.8,6.9),(0,10)])
    geo.extrude(mark,front-.2,front-.1,(235,252,234))
    return geo.arrays()


class Cell:
    def __init__(self,cfg):
        yaw,tilt=np.radians([9,4])
        co,si=np.cos(yaw), np.sin(yaw)
        st,ct=np.sin(tilt), np.cos(tilt)
        self.R=np.array([[co,si,0],[si*st,-co*st,-ct],[si*ct,-co*ct,st]])
        self.cfg=cfg
        self.is_side=False
        self.zmax=138
        self.scale=S*3.88
        self.center=np.array([PW*S/2,PH*S/2+self.scale*33,0])
        self.static_z=np.full((PH*S,PW*S),-10000.,np.float32)
        self.static_color=np.full((PH*S,PW*S,3),BG,np.uint8)
        geo=frame_geometry(cfg,108)
        self.paint(geo,self.static_z,self.static_color)
        self.drum=drum_geometry(cfg)
        self.shadow=cv2.GaussianBlur((self.static_z>-10000).astype(np.float32),(0,0),9*S)
        self.shadow=np.roll(self.shadow,(7*S,2*S),(0,1))
        flat=self.static_z<=-10000
        self.static_color[flat]=(np.array(BG)[None,:]-self.shadow[flat,None]*39).astype(np.uint8)

    def paint(self,geo,depth,image,rot=None,dz=0,dy=0):
        tri,clr,hatch=geo
        mat=self.R if rot is None else self.R@rot
        p=tri@(mat.T*self.scale)+self.center[None,None,:]
        if dy:
            p+=dy*self.scale*self.R[:,1]
        if dz:
            p+=dz*self.scale*self.R[:,2]
        raster(p,clr,hatch,depth,image, self.is_side)

    def render(self,pos,rot,angle):
        depth=self.static_z.copy()
        image=self.static_color.copy()
        c,s=np.cos(angle),np.sin(angle)
        matrix=np.array([[c,0,s],[0,1.,0],[-s,0,c]])
        self.paint(self.drum,depth,image,matrix)
        draw_pills(self,pos,rot,depth,image)
        edge_shadow(depth,image)
        return Image.fromarray(cv2.resize(image,(PW,PH),interpolation=cv2.INTER_AREA))


@njit
def section_face(image,depth,material,x0,x1):
    for y in range(len(depth)):
        if material[y]:
            for x in range(x0,x1):
                if depth[y,x]>0:
                    continue
                depth[y,x]=0.
                k=(.91+.12*(1.-y/len(depth)))-.12*((x+y)%(10*S)<S)
                image[y,x,0]=17*k
                image[y,x,1]=161*k
                image[y,x,2]=151*k


class SideCell(Cell):
    """Camera at positive X. The shaft runs left to right."""
    def __init__(self,cfg):
        self.cfg=cfg
        self.R=np.array([[0.,1,0],[0,0,-1],[1,0,0]])
        self.zmax=63
        self.scale=S*8.65
        self.center=np.array([SW*S/2, SH*S/2+25.8*self.scale,0])
        self.drum=drum_geometry(cfg,profile=True)
        self.polygon=drum_geometry(cfg,polygon_only=True)
        self.is_side=True
        self.z_rows=(self.center[1]-np.arange(SH*S))/self.scale
        sh.prepare(self.polygon)
        self.static_z=np.full((SH*S,SW*S),-10000.,np.float32)
        self.static_color=np.full((SH*S,SW*S,3),BG,np.uint8)
        self.make_sides()
        if cfg['guide']:
            self.make_cheeks()

    def make_sides(self):
        # Front and back end plates stay fixed, 30.4 mm apart.
        for sign in (-1,1):
            a,b=sorted((int(self.center[0]+sign*15.2*self.scale),
                        int(self.center[0]+sign*18.7*self.scale)))
            self.static_z[:,a:b]=24*self.scale
            self.static_color[:,a:b]=(173,195,202)
            i=np.arange(a,b)[None,:]
            j=np.arange(SH*S)[:,None]
            self.static_color[:,a:b][(i+j)%(8*S)<S]=(150,177,188)
            c=a if sign==1 else b
            self.static_color[:,c-1:c+1]=(85,118,132)
        a,b=[int(self.center[0]+q*self.scale) for q in (-15.2,15.2)]
        self.static_color[:,a:b]=(66,94,111)
        self.static_z[:,a:b]=-27*self.scale

    def make_cheeks(self):
        # The tapered guides are fixed at the front and rear of the inlet.
        lane=self.cfg['lane']*.5
        for zrow,z in enumerate(self.z_rows):
            if z<22.6 or z>45:
                continue
            p=lane+(15.2-lane)*np.clip((z-26)/19,0.,1.)
            for sign in (-1,1):
                a,b=sorted([round(self.center[0]+sign*x*self.scale) for x in (p,15.2)])
                self.static_z[zrow,a:b]=26*self.scale
                self.static_color[zrow,a:b]=(237,172,66)
                self.static_color[zrow,a:a+1]=(168,104,44)
                self.static_color[zrow,b-1:b]=(168,104,44)

    def render(self,pos,rot,angle):
        depth=self.static_z.copy()
        image=self.static_color.copy()
        c,s=np.cos(angle),np.sin(angle)
        matrix=np.array([[c,0,s],[0,1.,0],[-s,0,c]])
        tri,raw,hatch=self.drum
        transformed=tri@matrix.T
        normals=np.cross(transformed[:,1]-transformed[:,0],transformed[:,2]-transformed[:,0])
        normals/=np.maximum(1e-10,np.linalg.norm(normals,axis=1,keepdims=True))
        normals[normals[:,0]<0]*=-1
        diffuse=np.clip(normals@np.array([.7,-.2,.75]),-.75,1.)
        colors=(.76+.29*diffuse[:,None])*np.array([15,159,149])
        self.paint((transformed,colors,hatch),depth,image)
        # Cut the rotor at X=0. Back surfaces remain visible in the groove.
        material=sh.contains_xy(self.polygon,-s*self.z_rows,c*self.z_rows)
        half=self.cfg['span']/2
        x0=round(self.center[0]-half*self.scale)
        x1=round(self.center[0]+half*self.scale)
        section_face(image,depth,material,x0,x1)
        if half<14.8:
            # Radius 22 collars at both ends of the moving rotor.
            a=round(self.center[0]-14.8*self.scale)
            b=round(self.center[0]+14.8*self.scale)
            faces=np.abs(self.z_rows)<22
            section_face(image,depth,faces,a,x0)
            section_face(image,depth,faces,x1,b)
        draw_pills(self,pos,rot,depth,image)
        edge_shadow(depth,image)
        out=Image.fromarray(cv2.resize(image,(SW,SH),interpolation=cv2.INTER_AREA))
        return out


class Run:
    """A single measured trace. Ended traces are held at their last pose."""
    def __init__(self,path):
        self.path=Path(path)
        with np.load(path,allow_pickle=False) as d:
            self.cfg=json.loads(str(d['config']))
            self.t=d['time']
            self.pos=d['xyz']
            self.rot=d['rot']
            self.ang=d['angle']
            self.seed=int(d['seed'])
            self.status=str(d['status'])
            self.drops=int(d['drops'])
            self.pinch_ms=int(d['pinch_ms'])
        if self.t[0]!=0. or np.any(np.diff(self.t)<=0):
            raise ValueError(f'Bad timestamps in {path}')
        if not all(np.isfinite(m).all() for m in (self.pos,self.rot,self.t,self.ang)):
            raise ValueError(f'Non-finite frame in {path}')
        if not np.allclose(self.rot@self.rot.swapaxes(-1,-2),np.eye(3),atol=.00001):
            raise ValueError(f'Invalid orientations in {path}')
        if not np.allclose(np.linalg.det(self.rot),1):
            raise ValueError(f'Frame violates right-handed coordinates in {path}')
        self.total=self.pos.shape[1]
        self.count=np.maximum.accumulate(self.pos[:,:,2]<-32.,axis=0).sum(axis=1)
        self.exits=self.t[np.diff(self.count,prepend=0)>0]
        if self.count[-1]!=self.drops:
            raise ValueError(f'Trace crossings and logged drops differ in {path}')
        with next(path.parent.glob('cycles*.csv')).open() as file:
            records=[r for r in csv.DictReader(file) if r['pill']==self.cfg['pill']
                     and r['design']==self.cfg['name'] and int(r['seed'])==self.seed]
        exits=set(np.where((self.pos[:,:,2]<-32).any(axis=0))[0])
        logged={int(ident) for r in records for ident in r['exits'].split()}
        if exits!=logged or self.status!=records[-1]['status'] or any(r['warnings'] for r in records):
            raise ValueError('Inconsistent trial or solver warning')
        if self.pinch_ms!=max(int(r['pinch_ms']) for r in records):
            raise ValueError('Force flag mismatch')
        print(f'{path.name} ... {self.total} pills, {self.status} at {self.t[-1]:.5f} s, {self.drops} out, crossings {self.exits} s',flush=True)
        self.cam=Cell(self.cfg)
        self.profile=SideCell(self.cfg)
        self.prev=None

    def sample(self,t):
        i=np.searchsorted(self.t,t+1e-8,side='right')-1
        i=min(len(self.t)-1,max(0,i))
        if i!=self.prev:
            self.front=self.cam.render(self.pos[i],self.rot[i],self.ang[i])
            self.side=self.profile.render(self.pos[i],self.rot[i],self.ang[i])
            self.prev=i
        return i

    def caption(self,i):
        if i==len(self.t)-1:
            if self.status=='stall':return 'Stalled with a force flag' if self.pinch_ms>=10 else 'Drum stalled'
            if self.status!='complete':return 'Run ended · '+self.status
            if self.drops==0:return 'Empty turn with a force flag' if self.pinch_ms>=10 else 'Empty turn'
            if self.drops==1:return 'One exit with a force flag' if self.pinch_ms>=10 else 'One pill released'
            return f'{self.drops} pills released in one turn'
        if self.t[i]<.48:return 'Pills settling'
        if any(0<=self.t[i]-v<.25 for v in self.exits):
            return 'Outlet crossing'
        if abs(self.ang[i])<.004:return 'Loading the pocket'
        if abs(self.ang[i]-np.pi)<.004:return 'Pocket over the outlet'
        return 'Turning the drum'


@lru_cache(None)
def font(size,weight):
    family='/System/Library/Fonts/'
    try:
        if weight=='mono':
            return ImageFont.truetype(family+'Menlo.ttc',size)
        style={'regular':5,'bold':0,'demi':2}[weight]
        return ImageFont.truetype(family+'Avenir Next.ttc',size,index=style)
    except OSError:
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if weight=='bold' else 'DejaVuSans.ttf',size)


class Board:
    def __init__(self,runs,speed):
        self.runs=runs
        self.speed=speed
        p,q=runs
        if p.seed!=q.seed or p.cfg['pill']!=q.cfg['pill'] or not np.array_equal(p.pos[0],q.pos[0]) or not np.array_equal(p.rot[0],q.rot[0]):
            raise ValueError('Initial pills or orientations do not match.')
        self.max_t=max(r.t[-1] for r in runs)
        c=p.cfg
        if not math.isclose(c['body_width'],29.6) or not math.isclose(c['gap'],30.4):
            raise ValueError('Unexpected drum or housing dimensions')
        for key in ['diameter','length','thickness','shape','mass','body_width','gap']:
            if p.cfg[key]!=q.cfg[key]:
                raise ValueError('Unmatched '+key)
        typ={'softgel':'softgel','diamond':'diamond','bevel':'beveled oval',
             'round':'round tablet','caplet':'caplet'}[c['shape']]
        title='Men’s multivitamin proxy' if c['pill']=='multi' else c['label']
        self.heading=f"{title}   /   {typ.capitalize()} model" 
        size=f"{c['length']:g} × {c['diameter']:g} × {c['thickness']:g} mm"
        self.subtitle=f"3D simulation  ·  {p.total} pieces in identical starting poses  ·  {size}  ·  {speed:g}× speed"
        self.profiles=[self.sketch(r.cfg) for r in runs]

    def label(self,x,y,text,size,weight='regular',color=NAVY,anchor='lm',limit=None):
        f=font(size,weight)
        if limit and f.getlength(text)>limit:
            raise ValueError(f'Label too wide for {limit} px ... {text}')
        self.pen.text((x,y),text,font=f,fill=color,anchor=anchor)

    def sketch(self,c):
        # A static section drawn from the actual unloaded XZ pocket geometry.
        h=PH-SH-14
        img=Image.new('RGB',(SW,h),'#EAF0F0')
        self.pen=ImageDraw.Draw(img)
        floor='Flat floor' if c['flat'] else 'Rounded floor'
        self.label(13,24,'Pocket profile',20,'bold')
        self.label(SW-13,24,floor,17,'demi',TEAL,'rm')
        rotor=drum_geometry(c,polygon_only=True)&sh.box(-13,10,13,23)
        zoom=4
        panel=Image.new('RGB',(SW*zoom,134*zoom),'#EAF0F0')
        d=ImageDraw.Draw(panel)
        pts=[(zoom*(SW/2+x*10),zoom*(229-z*10)) for x,z in rotor.exterior.coords]
        d.polygon(pts,fill='#18988F')
        d.line(pts,fill='#097B72',width=zoom,joint='curve')
        span=c['r']*10
        z0=c['seat']+(0 if c['flat'] else c['r'])
        ay=(229-(c['flare_z']+z0)*5)*zoom
        for sign in (-1,1):
            edge=(SW/2+sign*span)*zoom
            d.line((edge,ay,SW/2*zoom,ay),fill=NAVY,width=2*zoom)
            d.polygon([(edge,ay),(edge-8*sign*zoom,ay-4*zoom),(edge-8*sign*zoom,ay+4*zoom)],fill=NAVY)
        img.paste(panel.resize((SW,134),Image.Resampling.LANCZOS),(0,44))
        self.label(13,203,'Width at straight walls',17,'regular',MUTED)
        self.label(SW-13,203,f"{2*c['r']:g} mm",19,'demi',TEAL,'rm')
        return img

    def panel(self,canvas,run,t,x,j):
        i=run.sample(t)
        d=self.pen
        c=run.cfg
        titles={'common':'Common pocket','rotor':'Fitted pocket','guided':'Fitted pocket and guides',
                'edge':'On-edge pocket and guides' if c['shape']!='softgel' else 'Looser pocket and guides'}
        title=titles.get(c['name'],c['name'].replace('_',' ').capitalize())
        self.label(x,132,title,28,'bold',limit=520)
        detail=f"{c['span']:g} mm pocket along shaft  ·  {c['lane']:g} mm inlet gap"
        self.label(x+1,166,detail,19,'regular',MUTED,limit=508)
        n=run.count[i]
        bg,fg=[('#E5ECEE',MUTED),('#DBEFEC',TEAL),('#F8E4D9',WARM)][min(2,n)]
        d.rounded_rectangle((x+535,114,x+684,171),10,fill=bg)
        self.label(x+609,144,f"{n} out",23,'bold',fg,'mm')
        right=x+PW+16
        self.label(x+1,202,'Front cutaway',19,'demi',MUTED)
        deg=math.degrees(run.ang[i])
        self.label(x+PW-4,202,f'{0. if abs(deg)<.05 else deg:.1f}°',17,'mono',TEAL,'rm')
        self.label(right,202,'Side cutaway',19,'demi',MUTED)
        self.label(right+SW-3,202,'Rear',16,'regular',MUTED,'rm')
        self.label(right+SW-84,202,'Front',16,'regular',MUTED,'rm')
        d.line((right+SW-76,202,right+SW-48,202),fill=MUTED,width=2)
        d.polygon([(right+SW-44,202),(right+SW-52,198),(right+SW-52,206)],fill=MUTED)
        y=221
        canvas.paste(run.front,(x,y))
        canvas.paste(run.side,(right,y))
        canvas.paste(self.profiles[j],(right,y+SH+14))
        outcome=run.caption(i)
        stopped=i==len(run.t)-1
        color=(TEAL if run.status=='complete' and run.drops==1 and run.pinch_ms<10 else WARM) if stopped else NAVY
        self.label(x,883,outcome,23,'bold',color,limit=480)
        time_label=('Ended at ' if stopped else '')+f'{run.t[i]:.2f} s'
        self.label(x+684,883,time_label,17,'mono',MUTED,'rm')

    def picture(self,t):
        canvas=Image.new('RGB',(W,H),'#F8FAF9')
        self.pen=ImageDraw.Draw(canvas)
        d=self.pen
        d.rectangle((0,0,W,95),NAVY)
        self.label(32,32,self.heading,33,'bold','#FAFEFA')
        p,q=self.runs
        self.label(33,71,self.subtitle,19,'regular','#B9D7DD')
        self.label(W-35,30,f'SELECTED EXAMPLE   /   FILL {p.seed}',16,'demi','#B9D7DD','rm')
        self.label(W-35,66,f'{min(self.max_t,t):.2f} s',25,'mono','#F8FAF9','rm')
        d.rectangle((0,95,int(W*min(1,t/self.max_t)),99),'#18AD99')
        for i,run in enumerate(self.runs):
            self.panel(canvas,run,t,32+i*740,i)
        d.line((744,122,744,895),fill='#D8E1E3',width=2)
        d.line((32,911,W-32,911),fill='#D8E1E3',width=2)
        key=[('#18988F','Rotating drum'),('#A7BDC5','Fixed housing')]
        if q.cfg['guide']:key.append(('#EDAC42','Inlet guides'))
        for k,(swatch,legend) in enumerate(key):
            x=32+183*k
            d.rounded_rectangle((x,930,x+19,949),radius=3,fill=swatch)
            self.label(x+28,941,legend,17,'demi')
        self.label(W-32,931,'A force flag marks opposing loads of 0.5 N or more for at least 10 ms.',17,'regular',MUTED,'rm')
        self.label(W-32,957,'Selected simulations with approximate shapes, sizes, and colors.',17,'demi',NAVY,'rm')
        return canvas

    def write(self,path,fps):
        if path.exists():
            raise FileExistsError(path)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','16',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
        frames=math.ceil(self.max_t*fps/self.speed)
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(frames+1):
                frame=self.picture(min(self.max_t,n*self.speed/fps)).tobytes()
                repeats=1+round(fps*(.6 if n==0 else 2.4 if n==frames else 0))
                for _ in range(repeats):proc.stdin.write(frame)
            proc.stdin.close()
            if proc.wait()!=0:
                raise RuntimeError('Video encoding failed.')
        print(path,flush=True)


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('traces',type=Path,nargs='+',help='One or more pairs, reference then modified')
    arg.add_argument('--group',choices=['tablets','supplements','other'],default='other')
    arg.add_argument('--fps',type=int,default=25)
    arg.add_argument('--speed',type=float,default=.25)
    arg.add_argument('--frame',type=float,nargs='+',help='Seconds for optional stills, one per pair')
    arg.add_argument('--stills-only',action='store_true')
    arg.add_argument('--folder',type=Path,default=ROOT)
    a=arg.parse_args()
    if len(a.traces)%2 or (a.frame and len(a.traces)//2!=len(a.frame)):
        arg.error('Pass two traces per comparison and optionally one still time per comparison.')
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    movies=[]
    for j in range(0,len(a.traces),2):
        runs=[Run(p) for p in a.traces[j:j+2]]
        board=Board(runs,a.speed)
        base=f"product_{runs[0].cfg['pill']}_s{runs[0].seed}_{stamp}"
        if a.frame:
            path=a.folder/(base+'.png')
            with open(path,'xb') as file:
                board.picture(a.frame[j//2]).save(file,format='PNG')
            print(path,flush=True)
        if not a.stills_only:
            path=a.folder/(base+'.mp4')
            board.write(path,a.fps)
            movies.append(path)
    if len(movies)>1:
        sequence=''.join(f"file 'file:{movie.resolve()}'\n" for movie in movies)
        path=a.folder/f"product_comparison_{stamp}.mp4"
        subprocess.run(['ffmpeg','-v','error','-n','-protocol_whitelist','file,pipe,fd','-f','concat','-safe','0','-i','pipe:0',
                        '-c','copy','-movflags','+faststart',str(path)],input=sequence.encode(),check=True)
        print(path)

if __name__=='__main__':
    main()

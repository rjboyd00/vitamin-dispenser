"""Compare two rigid-body traces with matching fill and drum geometry.

Python 3.11, NumPy, Numba, Shapely 2.1+, Pillow, OpenCV, and FFmpeg.
Run from the axial study folder, with the reference NPZ first.
  python source/blade_replay_261229_1837.py results/blade_example722_261229_1835/*.npz
  python source/blade_replay_261229_1837.py results/blade_example701_261229_1835/*.npz
The replay samples the recorded capsule centers, axes, barrel angle, and X
translation. The blade lies at X = home + lift, as in the pilot records.
The side section hides the sweeper to show capsule alignment in the groove.
Use --frame 1.0 --output <new filename.png> to export the inlet closeup.
"""
import argparse
import csv
import re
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
PW,PH=328,610
SW,SH=340,200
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
def capsules(points, axes, halfspan, r, depth, image):
    """Intersect a camera ray with the cylindrical part and its two spherical ends."""
    h,w=depth.shape
    rr=r*r
    for i in range(len(points)):
        ox,oy,oz=points[i]
        vx,vy,vz=axes[i]
        if not np.isfinite(ox+oy+oz+vx+vy+vz):
            continue
        xmin=max(0,int(ox-r-abs(vx)*halfspan))
        xmax=min(w,int(ox+r+abs(vx)*halfspan+1))
        ymin=max(0,int(oy-r-abs(vy)*halfspan))
        ymax=min(h,int(oy+r+abs(vy)*halfspan+1))
        q=vx*vx+vy*vy
        for y in range(ymin,ymax):
            dy=y-oy
            for x in range(xmin,xmax):
                dx=x-ox
                nearest=-1e12
                along=dx*vx+dy*vy
                center=0.
                if q>1e-10:
                    d=rr*q-(dx*vy-dy*vx)**2
                    if d>=0.:
                        z=(along*vz+math.sqrt(d))/q
                        c=along+vz*z
                        if -halfspan<=c<=halfspan:
                            nearest=z
                            center=c
                for c in (-halfspan,halfspan):
                    d=rr-(dx-c*vx)**2-(dy-c*vy)**2
                    if d>=0.:
                        z=c*vz+math.sqrt(d)
                        if z>nearest:
                            nearest=z
                            center=c
                if nearest+oz<=depth[y,x]:
                    continue
                depth[y,x]=nearest+oz
                nx=(dx-vx*center)/r
                ny=(dy-vy*center)/r
                nz=(nearest-vz*center)/r
                lit=max(0.,-.36*nx-.68*ny+.638*nz)
                shine=max(0.,-.199*nx-.376*ny+.905*nz)**30
                rim=max(0.,1-nz)
                face=along+vz*nearest
                base=(247,104,70) if face>0 else (255,237,203)
                gain=(.69+.31*lit-.11*rim)
                if abs(face)<.035*r:
                    gain*=.82
                for k in range(3):
                    image[y,x,k]=min(255,base[k]*gain+shine*76+rim*11)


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
    geo.extrude(sh.box(-32,-31,32,52),12.7,15,(81,106,118))
    circle=sh.Point(0,0).buffer(22.5,quad_segs=64)
    for sign,path in [(-1,cfg['left']),(1,cfg['right'])]:
        wall=sh.Polygon([*path,(32*sign,52),(33*sign,51),(33*sign,-26),
                         (28*sign,-31),(7*sign,-31),(7*sign,-8),(path[0][0],-8)])-circle
        for z in (-17,17,37):
            hole=sh.Point(26*sign,z).buffer(1.8)
            wall=wall-hole
            geo.extrude(sh.Point(26*sign,z).buffer(1.35),-8,12.7,(105,133,146))
        geo.extrude(wall,-8.5,12.7,steel,True)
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
    groove=sh.Point(0,z0).buffer(r,quad_segs=24).union(sh.Polygon([
        (-r,z0),(r,z0),(r,hi),(w,23),(-w,23),(-r,hi)]))
    drum=sh.Point(0,0).buffer(22,quad_segs=64)-groove
    shaft=sh.Point(0,0).buffer(5.7,quad_segs=24)&sh.box(-6,-6,6,4.4)
    if polygon_only:
        return drum
    half=cfg['width']/2
    if profile:
        geo.extrude(drum, -half, half,(25,168,153),back=True)
        return geo.arrays()
    geo.extrude(drum-shaft,-8.3,half,(18,162,148),True)
    geo.extrude(shaft,-8.4,12.4,(13,90,91))
    mark=sh.Polygon([(-1.8,6.9),(1.8,6.9),(0,10)])
    geo.extrude(mark,-8.5,-8.4,(235,252,234))
    return geo.arrays()


class Cell:
    def __init__(self,cfg,inset=False):
        yaw,tilt=np.radians([0,0] if inset else [7,3])
        co,si=np.cos(yaw), np.sin(yaw)
        st,ct=np.sin(tilt), np.cos(tilt)
        self.R=np.array([[co,si,0],[si*st,-co*st,-ct],[si*ct,-co*ct,st]])
        self.cfg=cfg
        self.is_side=False
        self.scale=S*(13.4 if inset else 3.67)
        self.w,self.h=(SW,SH) if inset else (PW,PH)
        self.center=np.array([self.w*S/2,self.h*S/2+self.scale*(23.35 if inset else 33),0])
        self.static_z=np.full((self.h*S,self.w*S),-10000.,np.float32)
        self.static_color=np.full((self.h*S,self.w*S,3),BG,np.uint8)
        geo=frame_geometry(cfg,108)
        self.paint(geo,self.static_z,self.static_color)
        self.drum=drum_geometry(cfg)
        self.blade=None
        if cfg.get('blade'):
            b=cfg['blade']
            sign=1 if b['end']>b['home'] else -1
            tip,z=b['home'],b['bottom']+.8
            arc=[(tip+sign*.8*(math.cos(t)-1),z+.8*math.sin(t))
                for t in np.linspace(-math.pi/2,math.pi/2,13)]
            back=tip-sign*23
            section=sh.Polygon([(back,z-.8),*arc,(back,z+.8)])
            sweeper=Geometry()
            sweeper.extrude(section,-12.25,12.25,(255,180,22))
            self.blade=sweeper.arrays()
        self.shadow=cv2.GaussianBlur((self.static_z>-10000).astype(np.float32),(0,0),9*S)
        self.shadow=np.roll(self.shadow,(7*S,2*S),(0,1))
        flat=self.static_z<=-10000
        self.static_color[flat]=(np.array(BG)[None,:]-self.shadow[flat,None]*39).astype(np.uint8)

    def paint(self,geo,depth,image,rot=None,dx=0,dy=0):
        tri,clr,hatch=geo
        mat=self.R if rot is None else self.R@rot
        p=tri@(mat.T*self.scale)+self.center[None,None,:]
        if dy:
            p+=dy*self.scale*self.R[:,1]
        if dx:
            p+=dx*self.scale*self.R[:,0]
        raster(p,clr,hatch,depth,image, self.is_side)

    def render(self,pos,axes,angle,lift,slide):
        depth=self.static_z.copy()
        image=self.static_color.copy()
        c,s=np.cos(angle),np.sin(angle)
        matrix=np.array([[c,0,s],[0,1.,0],[-s,0,c]])
        self.paint(self.drum,depth,image,matrix,dy=slide)
        if self.blade is not None:
            self.paint(self.blade,depth,image,dx=lift)
        use=(pos[:,2]>-44)&(pos[:,2]<138)
        pts=pos[use]@(self.R.T*self.scale)+self.center[None,:]
        ax=axes[use]@self.R.T
        ax/=np.linalg.norm(ax,axis=1)[:,None]
        radius=self.cfg['diameter']*.5
        halfspan=self.cfg['length']*.5-radius
        capsules(pts,ax,halfspan*self.scale,radius*self.scale,depth,image)
        edge_shadow(depth,image)
        return Image.fromarray(cv2.resize(image,(self.w,self.h),interpolation=cv2.INTER_AREA))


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
    """Camera at positive X. The barrel axis and its motion run left to right."""
    def __init__(self,cfg):
        self.cfg=cfg
        self.R=np.array([[0.,1,0],[0,0,-1],[1,0,0]])
        self.scale=S*10.1
        self.center=np.array([SW*S/2, SH*S/2+21.15*self.scale,0])
        self.drum=drum_geometry(cfg,profile=True)
        self.polygon=drum_geometry(cfg,polygon_only=True)
        self.is_side=True
        self.z_rows=(self.center[1]-np.arange(SH*S))/self.scale
        sh.prepare(self.polygon)
        self.static_z=np.full((SH*S,SW*S),-10000.,np.float32)
        self.static_color=np.full((SH*S,SW*S,3),BG,np.uint8)
        self.make_sides()

    def make_sides(self):
        # Front and back end plates stay fixed, 25.4 mm apart.
        for sign in (-1,1):
            a,b=sorted((int(self.center[0]+sign*12.7*self.scale),
                        int(self.center[0]+sign*16.7*self.scale)))
            self.static_z[:,a:b]=24*self.scale
            self.static_color[:,a:b]=(173,195,202)
            i=np.arange(a,b)[None,:]
            j=np.arange(SH*S)[:,None]
            self.static_color[:,a:b][(i+j)%(8*S)<S]=(150,177,188)
            c=a if sign==1 else b
            self.static_color[:,c-1:c+1]=(85,118,132)
        a,b=[int(self.center[0]+q*self.scale) for q in (-12.7,12.7)]
        self.static_color[:,a:b]=(66,94,111)
        self.static_z[:,a:b]=-27*self.scale

    def render(self,pos,axes,angle,slide):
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
        self.paint((transformed,colors,hatch),depth,image,dy=slide)
        # Cut the rotor at X=0. Back surfaces remain visible in the groove.
        material=sh.contains_xy(self.polygon,-s*self.z_rows,c*self.z_rows)
        half=self.cfg['width']/2
        x0=round(self.center[0]+(slide-half)*self.scale)
        x1=round(self.center[0]+(slide+half)*self.scale)
        section_face(image,depth,material,x0,x1)
        use=(pos[:,2]>-40)&(pos[:,2]<55)
        pts=pos[use]@(self.R.T*self.scale)+self.center[None,:]
        ax=axes[use]@self.R.T
        ax/=np.linalg.norm(ax,axis=1)[:,None]
        radius=self.cfg['diameter']*.5
        halfspan=self.cfg['length']*.5-radius
        capsules(pts,ax,halfspan*self.scale,radius*self.scale,depth,image)
        edge_shadow(depth,image)
        out=Image.fromarray(cv2.resize(image,(SW,SH),interpolation=cv2.INTER_AREA))
        return out


class Run:
    def __init__(self, trace):
        self.path=Path(trace)
        a=np.load(trace,allow_pickle=False)
        self.cfg=json.loads(str(a['config']))
        if self.cfg.get('shape','capsule')!='capsule':
            raise ValueError('This renderer needs spherocylinder traces.')
        self.t=a['time']
        self.ang=a['angle']
        self.pos=a['xyz']
        self.axis=a['axis']
        self.lift=a['lift']
        self.slide=a['slide']
        self.total=len(self.pos[0])
        if self.pos.shape!=(len(self.t),self.total,3) or self.axis.shape!=self.pos.shape:
            raise ValueError('Centers and axes must be T × N × 3.')
        self.count=np.sum(np.maximum.accumulate(self.pos[:,:,2]<-32,axis=0),axis=1)
        self.drop_times=list(np.repeat(self.t,np.diff(self.count,prepend=0)))
        if not np.allclose(np.linalg.norm(self.axis,axis=2),1.,atol=1e-4):
            raise ValueError('All capsule axes must be unit vectors.')
        if not np.all(np.diff(self.t)>0) or not np.isfinite(self.slide).all():
            raise ValueError('Time must be increasing and slide positions finite.')
        self.seed=re.search(r'_s(\d+)_',self.path.stem).group(1)
        self.last=None
        self.rows_csv=[]
        summary=next(self.path.parent.glob('cycles_*.csv'))
        with summary.open() as f:
            for r in csv.DictReader(f):
                if r['seed']==self.seed and r['variant']==self.cfg['name']:
                    self.rows_csv.append(r)
        if not self.rows_csv:
            raise ValueError('Missing per-attempt data')
        for row in self.rows_csv:
            drops=sum(float(row['start'])<=t<=float(row['end']) for t in self.drop_times)
            if drops!=int(row['drops']):
                raise ValueError(f'Outlet mismatch in {row}')
        if abs(self.t[-1]-float(self.rows_csv[-1]['end']))>.001:
            raise ValueError('Incomplete recording')
        self.cells=Cell(self.cfg), Cell(self.cfg,inset=True), SideCell(self.cfg)
        self.blade=self.cfg.get('blade')
        self.inward=np.zeros_like(self.lift)
        if self.blade:
            b=self.blade
            self.tip=b['home']+self.lift
            self.inward=self.lift*np.sign(b['end']-b['home'])
            error=abs(self.inward.max()-float(self.rows_csv[0]['stroke_mm']))
            if error>.01:raise ValueError('Measured stroke differs from trial record')
        print(self.cfg['name'], self.seed, len(self.t),'samples, inward blade stroke',
              np.max(self.inward), 'mm, outlet times', self.drop_times,flush=True)

    def sample(self,t):
        right=np.searchsorted(self.t,t)
        i=min(len(self.t)-1,right)
        if i and abs(self.t[i-1]-t)<abs(self.t[i]-t):
            i-=1
        if i!=self.last:
            front,detail,side=self.cells
            p,a,r,s=self.pos[i],self.axis[i],self.ang[i],self.slide[i]
            self.front=front.render(p,a,r,self.lift[i],s)
            self.side=side.render(p,a,r,s)
            self.detail=detail.render(p,a,r,self.lift[i],s)
            self.last=i
        return i

    def caption(self,t,i):
        ended=t>=self.t[-1]-1e-5
        current=next((r for r in self.rows_csv if float(r['end'])>=self.t[i]-.0001), self.rows_csv[-1])
        n=int(current['cycle'])
        if ended:
            event={'stall':'Drum stalled','complete':'Completed','timeout':'Timed out','blade_block':'Blade failed to retract'}[current['status']]
            note='one drop' if int(current['drops'])==1 else 'no drop' if int(current['drops'])==0 else 'multiple drops'
            return f"{event}  ·  {note}  ·  {self.t[-1]:.2f} s"
        if self.t[i]<float(current['start'])-.0001:
            return 'Capsules settling'
        if any(0<=self.t[i]-v<.30 for v in self.drop_times):
            return 'Capsule passed the outlet'
        motion=np.flatnonzero(self.inward>.02)
        if len(motion) and motion[0]<=i<=motion[-1]:
            return 'Blade advancing' if i<np.argmax(self.inward) else 'Blade returning' if np.abs(self.inward[i])<.5*self.inward.max() else 'Blade extended'
        if abs(self.ang[i])<.004:return 'Holding the pocket at the inlet'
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
        self.max_t=max(r.t[-1] for r in runs)
        b=runs[1].blade
        self.request=abs(b['end']-b['home'])
        self.ymax=math.ceil(self.request)
        self.heading='A     Short nudge at the inlet' if self.request<5 else 'B     Deep sweep across the inlet'
        if not self.request or runs[0].blade:
            raise ValueError('Provide a matched reference and blade trace.')

    def label(self,x,y,text,size,weight='regular',color=NAVY,anchor='lm',limit=None):
        f=font(size,weight)
        if limit and f.getlength(text)>limit:
            raise ValueError(f'Label too wide for {limit} px ... {text}')
        self.pen.text((x,y),text,font=f,fill=color,anchor=anchor)

    def chart(self,canvas,run,i,x,y):
        d=self.pen
        d.rectangle((x,y,x+SW-1,y+141),fill='#EDF2F2')
        self.label(x+12,y+22,'Blade travel',18,'demi')
        value=run.inward[i]
        if abs(value)<.005:value=0.
        self.label(x+SW-12,y+22,f'{value:.2f} mm' if run.blade else 'No blade',18,'mono',TEAL,'rm')
        floor=y+106
        amp=58.
        left=x+40
        right=x+SW-18
        for fraction in (0,.5,1):
            level=floor-fraction*amp
            d.line((left,level,right,level),fill='#859CA4' if fraction==0 else '#CCD9D9')
            self.label(left-7,level,f'{fraction*self.ymax:g}',13,'mono',MUTED,'rm')
        start=.75
        end=1.35
        dx=(right-left)/(end-start)
        self.label(left,y+126,f'{start:.2f} s',13,'mono',MUTED)
        self.label(right,y+126,f'{end:.2f} s',13,'mono',MUTED,'rm')
        if run.t[i]<start:return
        ix=min(i,int(np.searchsorted(run.t,end)))
        indices=np.arange(np.searchsorted(run.t,start),ix+1)
        times=run.t[indices]
        pts=np.stack([left+(times-start)*dx,floor-amp*run.inward[indices]/self.ymax],axis=1)
        if len(pts)>1:
            d.line([tuple(v) for v in pts],fill=TEAL,width=3,joint='curve')
        a,b=pts[-1]
        d.ellipse((a-4,b-4,a+4,b+4),fill='#C95E27')

    def panel(self,canvas,run,t,x):
        i=run.sample(t)
        d=self.pen
        b=run.blade
        title='With a sliding blade' if b else 'Without a blade'
        self.label(x,132,title,28,'bold',limit=520)
        detail=f"{self.request:g} mm target stroke from the right  ·  {b['limit']:g} N limit" if b else f"{run.cfg['width']:g} mm drum  ·  Same funnel and vibration"
        self.label(x+1,166,detail,19,'regular',MUTED,limit=511)
        d.rounded_rectangle((x+535,114,x+684,171),10,fill='#DBEFEC')
        self.label(x+609,144,f"{run.count[i]} out",23,'bold',TEAL,'mm')
        right=x+PW+16
        self.label(x+1,210,'Front cutaway',19,'demi',MUTED)
        deg=(math.degrees(run.ang[i])+180)%360-180
        self.label(x+PW-4,210,f'{0. if abs(deg)<.05 else deg:.1f}°',17,'mono',TEAL,'rm')
        self.label(right,210,'Inlet close-up',19,'demi',MUTED)
        if b:
            self.label(right+SW-1,210,f"Tip X {run.tip[i]:+.2f} mm",15,'mono',TEAL,'rm')
        y=235
        canvas.paste(run.front,(x,y))
        canvas.paste(run.detail,(right,y))
        self.label(right,461,'Side cutaway',19,'demi',MUTED)
        self.label(right+SW,461,'Blade hidden' if b else 'No blade',16,'regular',MUTED,'rm')
        canvas.paste(run.side,(right,484))
        self.chart(canvas,run,i,right,703)
        outcome=run.caption(t,i)
        color=WARM if outcome.startswith(('Drum stalled','Timed out','Blade failed')) else NAVY
        self.label(x,877,outcome,21,'bold',color,limit=495)
        if b:
            peak=np.max(run.inward[:i+1])
            self.label(x+684,877,f'Peak {peak:.2f} mm',16,'mono',TEAL,'rm')

    def picture(self,t):
        canvas=Image.new('RGB',(W,H),'#F8FAF9')
        self.pen=ImageDraw.Draw(canvas)
        d=self.pen
        d.rectangle((0,0,W,95),NAVY)
        self.label(32,32,self.heading,33,'bold','#FAFEFA')
        p=self.runs[0]
        sub=f"3D simulation  ·  {p.total} capsules in the same starting positions  ·  {p.cfg['length']:g} × {p.cfg['diameter']:g} mm  ·  {self.speed:g}× speed"
        self.label(33,71,sub,19,'regular','#B9D7DD')
        self.label(W-35,30,f'SELECTED EXAMPLE   /   FILL {p.seed}',16,'demi','#B9D7DD','rm')
        self.label(W-35,66,f'{min(self.max_t,t):.3f} s',25,'mono','#F8FAF9','rm')
        d.rectangle((0,95,int(W*min(1,t/self.max_t)),99),'#18AD99')
        for i,run in enumerate(self.runs):
            self.panel(canvas,run,t,32+i*740)
        d.line((744,122,744,895),fill='#D8E1E3',width=2)
        d.line((32,908,W-32,908),fill='#D8E1E3',width=2)
        d.line((37,934,67,934),fill='#EBB438',width=5)
        self.label(81,934,'Blade',18,'demi')
        self.label(165,934,'The plot shows inward travel from the retracted position.',17,'regular',MUTED)
        self.label(32,962,'At X = 0, the blade tip is directly above the drum axis.',17,'regular',MUTED)
        self.label(W-32,934,'Both housings use the same vibration program.',17,'regular',MUTED,'rm')
        self.label(W-32,962,'Selected to illustrate one outcome. See the full trial set for rates.',17,'demi',NAVY,'rm')
        return canvas

    def write(self,path,fps):
        if path.exists():
            raise FileExistsError(path)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
        frames=math.ceil(self.max_t*fps/self.speed)
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(-round(.55*fps),frames+round(2.3*fps)+1):
                t=min(self.max_t,max(0,n*self.speed/fps))
                proc.stdin.write(self.picture(t).tobytes())
            proc.stdin.close()
            if proc.wait()!=0:
                raise RuntimeError('Video encoding failed.')
        print(path)


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('traces',type=Path,nargs=2)
    arg.add_argument('--fps',type=int,default=50)
    arg.add_argument('--speed',type=float,default=.25)
    arg.add_argument('--output',type=Path)
    arg.add_argument('--frame',type=float)
    a=arg.parse_args()
    if a.speed<=0 or a.fps<1:
        arg.error('Use a positive frame rate and speed.')
    runs=[Run(case) for case in a.traces]
    if runs[0].seed!=runs[1].seed or not np.allclose(runs[0].pos[0],runs[1].pos[0]) or not np.allclose(runs[0].axis[0],runs[1].axis[0]):
        raise ValueError('Both cases must use the same starting fill.')
    for dim in ('length','diameter'):
        if runs[0].cfg[dim]!=runs[1].cfg[dim]:
            raise ValueError('Both traces must use matching capsule sizes.')
    board=Board(runs,a.speed)
    if a.frame is not None:
        if not a.output or a.output.exists():
            arg.error('Supply a fresh --output file for this frame.')
        board.picture(a.frame).save(a.output)
    else:
        board.write(a.output or ROOT/datetime.now().strftime(f'blade_fill_{runs[1].seed}_%y%m%d_%H%M.mp4'),a.fps)


if __name__=='__main__':
    main()

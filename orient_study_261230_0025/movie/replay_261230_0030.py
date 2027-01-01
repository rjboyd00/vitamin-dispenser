"""Two archived first-command 3D traces. Run with the trace directory as the sole argument.
Uses NumPy, SciPy, Numba, Shapely 2.1+, OpenCV, Pillow, and FFmpeg.
The front cover and nearest bottle face are hidden. The side view sections the drum at X=0.
Actuator graph shows measured translations and is magnified independently from the geometry.
All capsule positions, orientations, and drum offsets come from matched 5 ms simulation frames.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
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
BG=(236,241,242)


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
    color=(255,193,75) if c['shape']=='softgel' else (255,220,128)
    focus=np.flatnonzero(use)==camera.focus
    for group,tint in [(~focus,color),(focus,(253,111,89))]:
        if group.any():
            pill_facets(points[group],rmat[group],shell*camera.scale,faces,normals,smooth,tint,depth,image)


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
        for z in (-15,37):
            hole=sh.Point(27*sign,z).buffer(1.8)
            wall=wall-hole
            geo.extrude(sh.Point(27*sign,z).buffer(1.35),-8,15.2,(105,133,146))
        geo.extrude(wall,-8.5,15.2,steel,True)
        geo.extrude(sh.Polygon([(14*sign,52),(32*sign,52),(32*sign,56),
                               (19.6*sign,56),(19.6*sign,71),(16*sign,71),
                               (16*sign,56),(14*sign,56)]),-.5,7,(77,108,129),True)
    if cfg.get('sealed'):
        for lo,hi in [(-31,-14),(14,31)]:
            geo.extrude(sh.box(lo,52,hi,56),-15.2,15.2,(77,108,129),True)
    return geo.arrays()


def drum_geometry(cfg,profile=False,polygon_only=False):
    geo=Geometry()
    groove=sh.Polygon(cfg['cut'])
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
        self.center=np.array([PW*S/2,PH*S/2+self.scale*31,0])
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

    def render(self,pos,rot,angle,dy,dz):
        depth=self.static_z.copy()
        image=self.static_color.copy()
        c,s=np.cos(angle),np.sin(angle)
        matrix=np.array([[c,0,s],[0,1.,0],[-s,0,c]])
        self.paint(self.drum,depth,image,matrix,dz,dy)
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
        self.scale=S*8.1
        self.center=np.array([SW*S/2, SH*S/2+27*self.scale,0])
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
            low,high=self.cfg['taper']
            if z<22.6 or z>high:
                continue
            p=lane+(15.2-lane)*np.clip((z-low)/(high-low),0.,1.)
            for sign in (-1,1):
                a,b=sorted([round(self.center[0]+sign*x*self.scale) for x in (p,15.2)])
                self.static_z[zrow,a:b]=26*self.scale
                self.static_color[zrow,a:b]=(237,172,66)
                self.static_color[zrow,a:a+1]=(168,104,44)
                self.static_color[zrow,b-1:b]=(168,104,44)

    def render(self,pos,rot,angle,dy,dz):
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
        self.paint((transformed,colors,hatch),depth,image,None,dz,dy)
        # Cut the rotor at X=0. Back surfaces remain visible in the groove.
        local=self.z_rows-dz
        material=sh.contains_xy(self.polygon,-s*local,c*local)
        half=self.cfg['span']/2
        x0=round(self.center[0]+(dy-half)*self.scale)
        x1=round(self.center[0]+(dy+half)*self.scale)
        section_face(image,depth,material,x0,x1)
        if half<14.8:
            # Radius 22 collars at both ends of the moving rotor.
            a=round(self.center[0]+(dy-14.8)*self.scale)
            b=round(self.center[0]+(dy+14.8)*self.scale)
            faces=np.abs(local)<22
            section_face(image,depth,faces,a,x0)
            section_face(image,depth,faces,x1,b)
        draw_pills(self,pos,rot,depth,image)
        edge_shadow(depth,image)
        out=Image.fromarray(cv2.resize(image,(SW,SH),interpolation=cv2.INTER_AREA))
        return out



class Run:
    def __init__(self,path):
        with np.load(path,allow_pickle=False) as z:
            self.cfg=json.loads(str(z['config']))
            self.row=json.loads(str(z['row']))
            self.pos=z['xyz']
            self.rot=z['rot']
            self.ang=z['angle']
            self.t=z['time']
            self.yz=z['offset']
            self.raw=z['q0to2']
        self.pause=float(self.row['pause'])
        self.total=self.pos.shape[1]
        self.seed=int(self.row['seed'])
        self.status=self.row['status']
        self.drops=int(self.row['drops'])
        self.pinch_ms=int(self.row['pinch_ms'])
        self.count=np.maximum.accumulate(self.pos[:,:,2]<-32.,axis=0).sum(axis=1)
        self.exits=self.t[np.diff(self.count,prepend=0)>0]
        assert self.count[-1]==self.drops
        self.cam=Cell(self.cfg)
        self.profile=SideCell(self.cfg)
        self.focus=int(self.row['start_id'])
        self.cam.focus=self.profile.focus=self.focus
        self.prev=-1
    def sample(self,t):
        i=np.searchsorted(self.t,t+1e-8,side='right')-1
        i=min(len(self.t)-1,max(0,i))
        if i!=self.prev:
            self.front=self.cam.render(self.pos[i],self.rot[i],self.ang[i],*self.yz[i])
            self.side=self.profile.render(self.pos[i],self.rot[i],self.ang[i],*self.yz[i])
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

        assert {key for key in p.cfg if p.cfg[key]!=q.cfg[key]}=={'motion','name'}
        assert p.cfg['motion']=='fixed' and q.cfg['motion']=='YZ'
        self.heading="How a "+c['shape']+" lines up with the drum"
        self.subtitle=f"{c['pill']}   /   {c['length']:g} × {c['diameter']:g} × {c['thickness']:g} mm   ·   {p.total} pieces   ·   {c['drum']} cradle   ·   Straight track   ·   Playback at {speed:g}×"
    def label(self,x,y,text,size,weight='regular',color=NAVY,anchor='lm',limit=None):
        f=font(size,weight)
        if limit and f.getlength(text)>limit:
            raise ValueError(f'Label too wide for {limit} px ... {text}')
        self.pen.text((x,y),text,font=f,fill=color,anchor=anchor)

    def write(self,path,fps):
        if path.exists():
            raise FileExistsError(path)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','18',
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


    def panel(self,canvas,run,t,x,j):
        i=run.sample(t)
        d=self.pen
        c=run.cfg
        title=['Rotation only','Axial + vertical motion'][j]
        self.label(x,132,title,28,'bold',limit=520)
        detail=['Drum center locked during loading','±0.20 mm per axis at 18 Hz during loading'][j]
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
        self.gauge(run,i,right,y+SH+14)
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
        self.label(W-35,30,f'SELECTED EXAMPLE   /   SEED {p.seed}',16,'demi','#B9D7DD','rm')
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
        d.rounded_rectangle((32,957,51,976),radius=3,fill='#F96F59')
        self.label(60,967,'Tracked pill · Angle to shaft during loading',17,'demi')
        self.label(W-32,931,'Same initial poses and housing vibration. The graphs magnify drum motion.',17,'regular',MUTED,'rm')
        self.label(W-32,957,'One simulated example with rigid pills. Physical reliability remains unknown.',17,'demi',NAVY,'rm')
        return canvas

    def gauge(self,run,i,x,y):
        d=self.pen
        d.rounded_rectangle((x,y,x+SW,y+230),9,fill='#E7EFF1')
        self.label(x+14,y+22,'Drum travel during loading',18,'bold')
        dwell=run.cfg['dwell']
        dt=run.t[:i+1]-run.pause
        ix=np.where((dt>=-1e-5)&(dt<=dwell+1e-5))[0]
        for k,(name,color) in enumerate([('Along shaft  Y',TEAL),('Vertical  Z',WARM)]):
            a,b=x+14,x+SW-14
            line=y+85+77*k
            value=run.yz[i,k]
            self.label(a,line-36,name,16,'demi',color)
            self.label(b,line-36,f'{0 if abs(value)<.005 else value:+.2f} mm',16,'mono',color,'rm')
            d.line((a,line,b,line),fill='#A2B9C2')
            pts=[(a+(b-a)*dt[r]/dwell,line-run.yz[r,k]*92) for r in ix]
            if pts:
                d.line(pts,fill=color,width=3)
                u,v=pts[-1]
                d.ellipse((u-4,v-4,u+4,v+4),fill=color)
        self.label(a,y+207,'0 s',15,'demi',MUTED)
        idx=run.focus
        if dt[-1]>=dwell and str(idx)==run.row['lowest_id']:
            text=f"{float(run.row['start_deg']):.1f}° to {float(run.row['lowest_deg']):.1f}°"
        else:
            angle=math.degrees(math.acos(min(1,abs(run.rot[i,idx,1,2]))))
            text=f"Pill angle  {angle:.1f}°"
        self.label(x+SW//2,y+206,text,18,'bold',WARM,'mm')
        self.label(b,y+207,f'{dwell:g} s',15,'demi',MUTED,'rm')


if __name__=='__main__':
    folder=Path(sys.argv[1])
    runs=[Run(next(folder.glob(k+'_*npz'))) for k in ['fixed','yz']]
    b=Board(runs,.2)
    base=HERE/f"cradle_{runs[0].cfg['pill'].lower()}_s{runs[0].seed}_{datetime.now():%y%m%d_%H%M}"
    b.picture(runs[0].pause+.57).save(base.with_suffix('.png'))
    b.picture(b.max_t)
    print('Writing movie...',flush=True)
    b.write(base.with_suffix('.mp4'),20)
    stream=cv2.VideoCapture(str(base.with_suffix('.mp4')))
    n=0
    while True:
        ok,frame=stream.read()
        if not ok:break
        assert frame.shape==(H,W,3)
        n+=1
    assert n==math.ceil(b.max_t*20/b.speed)+61
    print(n,'decoded frames,',n/20,'s')

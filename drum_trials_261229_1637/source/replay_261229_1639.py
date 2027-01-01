"""Side-by-side 3D replay of two saved simulation traces.

Orthographic projection, analytically ray-traced spherocylinders, and a triangulated
section of the housing. Positions are sampled directly from the input traces.
The front plate and near bottle wall are removed to show the flow of parts.
Supply both trace files with the corresponding cycles CSV in their directory.
The demonstration was rendered using
python source/replay_261229_1639.py --case results/replay_261229_1648/original_s114_261229_1648.npz "Original funnel" "Integrated paddle   /   Pocket starts at 0°" "Drum stalled on the first attempt" --case results/replay_261229_1648/slant_y_s114_261229_1648.npz "Sloped shelf and vibration" "18 Hz, 1.9 g per axis   /   Pocket starts at −65°" "One drop, one miss, then a stall" --speed .5 --fps 50
Use Python 3.11, NumPy, Numba, Shapely >=2.1, Pillow, OpenCV, and FFmpeg.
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
PW,PH=514,696
W,H=1120,1008
NAVY='#123345'
MUTED='#436070'
TEAL='#006A65'
WARM='#A33F24'
BG=(238,242,242)


@njit
def raster(triangles, colors, stripes, depth, image):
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
                if z<=depth[y,x]:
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
        self.shapes.extend(tri)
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


def drum_geometry(cfg):
    geo=Geometry()
    r=cfg['r']
    z0=cfg['seat']+r
    hi=cfg['flare_z']
    w=r+cfg['flare']
    groove=sh.Point(0,z0).buffer(r,quad_segs=24).union(sh.Polygon([
        (-r,z0),(r,z0),(r,hi),(w,23),(-w,23),(-r,hi)]))
    drum=sh.Point(0,0).buffer(22,quad_segs=64)-groove
    shaft=sh.Point(0,0).buffer(5.7,quad_segs=24)&sh.box(-6,-6,6,4.4)
    geo.extrude(drum-shaft,-8.3,12.3,(18,162,148),True)
    geo.extrude(shaft,-8.4,12.4,(13,90,91))
    mark=sh.Polygon([(-1.8,6.9),(1.8,6.9),(0,10)])
    geo.extrude(mark,-8.5,-8.4,(235,252,234))
    return geo.arrays()


class Cell:
    def __init__(self,cfg):
        yaw,tilt=np.radians([12,6])
        co,si=np.cos(yaw), np.sin(yaw)
        st,ct=np.sin(tilt), np.cos(tilt)
        self.R=np.array([[co,si,0],[si*st,-co*st,-ct],[si*ct,-co*ct,st]])
        self.cfg=cfg
        self.scale=S*4.14
        self.center=np.array([PW*S/2,PH*S/2+self.scale*33,0])
        self.static_z=np.full((PH*S,PW*S),-10000.,np.float32)
        self.static_color=np.full((PH*S,PW*S,3),BG,np.uint8)
        geo=frame_geometry(cfg,108)
        self.paint(geo,self.static_z,self.static_color)
        self.drum=drum_geometry(cfg)
        paddle=Geometry()
        if cfg.get('paddle'):
            paddle.extrude(sh.Polygon(cfg['paddle']),cfg['paddle_y'],12.7,(255,168,38))
        self.paddle=paddle.arrays() if paddle.shapes else None
        self.shadow=cv2.GaussianBlur((self.static_z>-10000).astype(np.float32),(0,0),9*S)
        self.shadow=np.roll(self.shadow,(7*S,2*S),(0,1))
        flat=self.static_z<=-10000
        self.static_color[flat]=(np.array(BG)[None,:]-self.shadow[flat,None]*39).astype(np.uint8)

    def paint(self,geo,depth,image,rot=None,dz=0):
        tri,clr,hatch=geo
        mat=self.R if rot is None else self.R@rot
        p=tri@(mat.T*self.scale)+self.center[None,None,:]
        if dz:
            p+=dz*self.scale*self.R[:,2]
        raster(p,clr,hatch,depth,image)

    def render(self,pos,axes,angle,lift):
        depth=self.static_z.copy()
        image=self.static_color.copy()
        c,s=np.cos(angle),np.sin(angle)
        matrix=np.array([[c,0,s],[0,1.,0],[-s,0,c]])
        self.paint(self.drum,depth,image,matrix)
        if self.paddle is not None:
            self.paint(self.paddle,depth,image,dz=lift)
        use=(pos[:,2]>-44)&(pos[:,2]<138)
        pts=pos[use]@(self.R.T*self.scale)+self.center[None,:]
        ax=axes[use]@self.R.T
        ax/=np.linalg.norm(ax,axis=1)[:,None]
        radius=self.cfg['diameter']*.5
        halfspan=self.cfg['length']*.5-radius
        capsules(pts,ax,halfspan*self.scale,radius*self.scale,depth,image)
        edge_shadow(depth,image)
        return Image.fromarray(cv2.resize(image,(PW,PH),interpolation=cv2.INTER_AREA))


class Run:
    def __init__(self,trace,label,detail,verdict):
        a=np.load(trace,allow_pickle=False)
        self.cfg=json.loads(str(a['config']))
        if self.cfg.get('shape','capsule')!='capsule':
            raise ValueError('This renderer requires spherocylinder traces.')
        self.name=label
        self.note=detail
        self.outcome=verdict
        self.t=a['time']
        self.drop_times=[]
        self.shake=self.cfg.get('shake',0)
        self.ang=a['angle']
        self.pos=a['xyz']
        self.axis=a['axis']
        self.lift=a['lift']
        self.total=len(self.pos[0])
        if self.pos.shape!=(len(self.t),self.total,3) or self.axis.shape!=self.pos.shape:
            raise ValueError('Centers and axes must be T × N × 3.')
        self.cell=Cell(self.cfg)
        self.count=np.sum(np.maximum.accumulate(self.pos[:,:,2]<-32,axis=0),axis=1)
        self.drop_times=list(self.t[np.diff(self.count,prepend=0)>0])
        if not np.allclose(np.linalg.norm(self.axis,axis=2),1.,atol=1e-4):
            raise ValueError('All capsule axes must be unit vectors.')
        if not np.all(np.diff(self.t)>0):
            raise ValueError('Time samples must be strictly increasing.')
        self.last=None
        self.seed=re.search(r'_s(\d+)_',Path(trace).stem).group(1)
        summary=next(Path(trace).parent.glob('cycles_*.csv'))
        with summary.open() as file:
            self.rows_csv=[r for r in csv.DictReader(file)
                           if r['seed']==self.seed and r['variant']==self.cfg['name']]
        if not self.rows_csv:
            raise ValueError('Missing per-attempt summary.')
        for row in self.rows_csv:
            n=sum(float(row['start'])<=t<=float(row['end']) for t in self.drop_times)
            if n!=int(row['drops']):
                raise ValueError('Mismatch in outlet crossings.')
        if abs(self.t[-1]-float(self.rows_csv[-1]['end']))>.001:
            raise ValueError('Video does not include the complete run.')
        print(self.cfg['name'],self.seed,'outlet times',self.drop_times,flush=True)

    def mark_inlet(self, view):
        """Outline the lowest tip still in the inlet at the end of a stalled trace."""
        pos,axes=self.pos[-1],self.axis[-1]
        r=self.cfg['diameter']*.5
        h=self.cfg['length']*.5-r
        ztip=pos[:,2]-np.abs(axes[:,2])*h-r
        valid=(pos[:,2]>0)&(pos[:,2]<46)&(np.abs(pos[:,0])<20)
        if not valid.any():
            return view,None
        i=np.argmin(np.where(valid,ztip,np.inf))
        if ztip[i]>23:
            return view,None
        p,a=pos[i],axes[i]
        a=a/np.linalg.norm(a)
        ends=np.stack([p-a*h,p+a*h])@(self.cell.R.T*self.cell.scale)+self.cell.center
        phi=np.linspace(0,2*np.pi,48,endpoint=False)
        rings=np.stack([np.cos(phi),np.sin(phi)],axis=1)*(r*self.cell.scale+2)
        xy=ends[:,None,:2]+rings[None,:,:]
        hull=cv2.convexHull(np.rint(xy.reshape(-1,2)).astype(np.int32))
        overlay=np.array(view)
        hull=np.rint(hull*16/S).astype(np.int32)
        cv2.polylines(overlay,[hull],True,(43,51,51),5,cv2.LINE_AA,shift=4)
        cv2.polylines(overlay,[hull],True,(255,227,107),3,cv2.LINE_AA,shift=4)
        degrees=math.degrees(math.acos(np.clip(abs(a[1]),0,1)))
        return Image.fromarray(overlay),degrees

    def rows(self,t):
        right=np.searchsorted(self.t,t)
        i=min(len(self.t)-1,right)
        if i and abs(self.t[i-1]-t)<abs(self.t[i]-t):
            i-=1
        if i!=self.last:
            self.preview=self.cell.render(self.pos[i],self.axis[i],self.ang[i],self.lift[i])
            self.last=i
        return (self.preview,int(self.count[i]),math.degrees(self.ang[i]),
                float(self.t[i]),t>=self.t[-1]-1e-5)


@lru_cache(None)
def font(size,weight):
    family='/System/Library/Fonts/'
    try:
        if weight=='mono':
            return ImageFont.truetype(family+'Menlo.ttc',size)
        n={'regular':5,'bold':0,'demi':2}[weight]
        return ImageFont.truetype(family+'Avenir Next.ttc',size,index=n)
    except OSError:
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if weight=='bold' else 'DejaVuSans.ttf',size)


class Board:
    def __init__(self,runs,speed):
        self.runs=runs
        self.speed=speed
        self.max_t=max(r.t[-1] for r in runs)
        self.shake=any(r.shake for r in runs)

    def label(self,x,y,text,size,weight='regular',color=NAVY,anchor='lm',limit=None):
        f=font(size,weight)
        if limit and f.getlength(text)>limit:
            raise ValueError(f'Label too wide for {limit} px ... {text}')
        self.pen.text((x,y),text,font=f,fill=color,anchor=anchor)

    def picture(self,t):
        canvas=Image.new('RGB',(W,H),'#F8FAF9')
        self.pen=ImageDraw.Draw(canvas)
        d=self.pen
        d.rectangle((0,0,W,98),NAVY)
        self.label(32,34,'Two designs, one bottle fill',34,'bold','#FAFEFA')
        p=self.runs[0].cfg
        self.label(33,74,f"3D simulation    /    {p['length']:g} × {p['diameter']:g} mm capsules    /    {self.speed:g}× speed",19,'regular','#B9D7DD')
        self.label(W-35,33,f'ILLUSTRATIVE FILL   /   {self.runs[0].seed}',16,'demi','#B9D7DD','rm')
        self.label(W-35,72,f'{min(self.max_t,t):.2f} s',25,'mono','#F8FAF9','rm')
        d.rectangle((0,98,int(W*min(1,t/self.max_t)),102),'#18AD99')
        for i,run in enumerate(self.runs):
            x=32+i*542
            view,count,angle,elapsed,held=run.rows(t)
            self.label(x+1,135,run.name,26,'bold',NAVY,limit=510)
            self.label(x+1,166,run.note,18,'regular',MUTED,limit=512)
            stalled='stall' in run.outcome.lower()
            focus=None
            if stalled and held:
                view,focus=run.mark_inlet(view)
            canvas.paste(view,(x,190))
            for start in range(196,321,12):
                d.line((x+start,807,x+start+6,807),fill='#72919C',width=2)
            self.label(x+78,805,'Outlet',16,'demi',MUTED)
            d.rounded_rectangle((x+14,206,x+121,244),8,fill='#FFFFFF')
            pocket=(angle+180)%360-180
            self.label(x+67,226,f'{pocket:.1f}°',19,'mono',TEAL,'mm')
            d.rounded_rectangle((x+PW-125,206,x+PW-14,244),8,fill='#FFFFFF')
            self.label(x+PW-69,226,f'{count} out',20,'bold',TEAL if count else MUTED,'mm')
            if held:
                color=TEAL if count>0 and not stalled else WARM
                self.label(x+1,914,run.outcome,21,'bold',color,limit=508)
                note=f'Outlined capsule lies {focus:.0f}° off the shaft axis' if focus is not None else f'{run.total} capsules at the start'
                self.label(x+1,944,note+f'    /    End at {elapsed:.2f} s',17,'regular',MUTED,limit=510)
            else:
                attempt=next((int(r['cycle']) for r in run.rows_csv if elapsed<=float(r['end'])),len(run.rows_csv))
                status='Bottle opens' if elapsed<run.cfg.get('settle',.48) else f'Attempt {attempt}'
                if any(0<=elapsed-drop<.34 for drop in run.drop_times):
                    status='Capsule passed the outlet'
                self.label(x+1,914,status,21,'demi',NAVY)
                previous=run.rows_csv[attempt-2] if attempt>1 else None
                hint=f'{run.total} capsules at the start'
                if previous:
                    hint=f"Attempt {attempt-1} released "+('one capsule' if previous['drops']=='1' else 'no capsules')
                self.label(x+1,944,hint,17,'regular',MUTED)
        d.line((560,120,560,950),fill='#D8E1E3',width=2)
        d.line((32,963,W-32,963),fill='#D8E1E3',width=2)
        footer='The camera follows the housing. The angles show the pocket position relative to the inlet.'
        if not self.shake:
            footer='Front walls removed for visibility. Each panel follows a single simulated fill.'
        self.label(32,985,footer,17,'regular',MUTED)
        return canvas

    def write(self,path,fps):
        if path.exists():
            raise FileExistsError(path)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','16',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
        frames=math.ceil(self.max_t*fps/self.speed)
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(-round(.55*fps),frames+round(2.4*fps)+1):
                t=min(self.max_t,max(0,n*self.speed/fps))
                proc.stdin.write(self.picture(t).tobytes())
            proc.stdin.close()
            if proc.wait()!=0:
                raise RuntimeError('Video encoding failed.')
        print(path)


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--case',nargs=4,action='append',metavar=('TRACE','NAME','DETAIL','OUTCOME'),required=True)
    arg.add_argument('--fps',type=int,default=24)
    arg.add_argument('--speed',type=float,default=.35)
    arg.add_argument('--output',type=Path)
    arg.add_argument('--frame',type=float)
    a=arg.parse_args()
    if len(a.case)!=2 or a.speed<=0 or a.fps<1:
        arg.error('Provide two cases and a positive playback rate.')
    runs=[Run(*case) for case in a.case]
    if runs[0].seed!=runs[1].seed or not np.allclose(runs[0].pos[0],runs[1].pos[0]) or not np.allclose(runs[0].axis[0],runs[1].axis[0]):
        raise ValueError('Both cases must use the same starting fill.')
    for dim in ('length','diameter'):
        if runs[0].cfg[dim]!=runs[1].cfg[dim]:
            raise ValueError('Both traces must use matching capsule sizes.')
    for r in runs:
        print(r.name,r.total, r.t[[0,-1]], int(r.count[-1]), math.degrees(r.ang[-1]),flush=True)
    board=Board(runs,a.speed)
    if a.frame is not None:
        if not a.output or a.output.exists():
            arg.error('Supply a fresh --output file for this frame.')
        board.picture(a.frame).save(a.output)
    else:
        board.write(a.output or ROOT/datetime.now().strftime('feed_replay_%y%m%d_%H%M.mp4'),a.fps)


if __name__=='__main__':
    main()

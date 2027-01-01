"""Replay the selected BH1 8202 pair with two orthographic projections.
Use the trace folder as the argument. See the included notes for camera conventions.
"""
from pathlib import Path
from datetime import datetime
from functools import lru_cache
import sys,math,subprocess,json
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import ConvexHull
from numba import njit
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from profiles_261229_2304 import vertices
cv2.setNumThreads(1)
S=2
W,H=1544,950
NAVY='#102D3D'
TEAL='#036D67'
MUTED='#486573'
RED='#AC402B'
PAPER='#F7FAFA'
METAL='#A9C2C9'
DARK='#456578'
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
    color=(243,204,114)
    focus=np.flatnonzero(use)==camera.focus
    next_pill=np.flatnonzero(use)==camera.follower
    for group,tint in [(~(focus|next_pill),color),(focus,(253,111,89)),(next_pill,(117,201,255))]:
        if group.any():
            pill_facets(points[group],rmat[group],shell*camera.scale,faces,normals,smooth,tint,depth,image)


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


class Projection:
    """Side cut through the central rail or end view looking along the positive shaft."""
    def __init__(self,c,side):
        self.cfg=c
        self.side=side
        self.w,self.h=(478,592) if side else (230,371)
        self.scale=S*(5.52 if side else 4.48)
        self.center=np.array([self.scale*65.8 if side else S*self.w*.5,self.h*S-self.scale*36,0])
        self.R=np.array([[0.,1,0],[0,0,-1],[1,0,0]]) if side else np.array([[1.,0,0],[0,0,-1],[0,-1,0]])
        self.zmax=90
        self.focus=0; self.follower=2
        self.base=Image.new('RGB',(self.w*S,self.h*S),DARK)
        self.d=ImageDraw.Draw(self.base)
        if side:self.rail(c)
        else:self.throat(c)
    def xy(self,x,z):
        return self.center[0]+self.scale*x,self.center[1]-self.scale*z
    def region(self,points,fill,edge=None):
        pts=[self.xy(*p) for p in points]
        self.d.polygon(pts,fill=fill)
        if edge:self.d.line([*pts,pts[0]],fill=edge,width=S)
    def line(self,points,color,width=1):
        self.d.line([self.xy(*p) for p in points],fill=color,width=round(width*S))
    def rect(self,x0,x1,z0,z1,tint):
        self.region([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],tint)
    def rail(self,c):
        h=c['lane']/2
        lip=c['lip_z']; L=c['toe_len']
        def bed(y):
            u=-y-h
            return lip+c['grade']*max(0,u-L)+c['toe_grade']*min(u,L)
        floor=[(y,bed(y)) for y in (-73.2,-h-L,-h)]
        roof=[]
        path=c['roof_path']
        for (y0,z0),(y1,z1) in zip(path,path[1:]):
            for y in ([y0,-h-L,y1] if y0<-h-L<y1 else [y0,y1]):
                roof.append((y,bed(y)+z0+(z1-z0)*(y-y0)/(y1-y0)))
        self.rect(-85,32,-80,21.9,'#E7EFF0')
        self.rect(-85,-15.2,19,24,'#E7EFF0')
        self.region([(-73.2,23),*floor,(-h,22.6),(-15.2,22.6),(-15.2,-31),(-19.2,-31),(-19.2,23)],METAL)
        self.line(floor,'#F1FCFB',1.8)
        if roof:
            self.region([(-40,89),*roof,(-h,89)],METAL)
            self.line(roof,'#F1FCFB',1.6)
        self.rect(15.2,20,-31,90,METAL)
        self.rect(h,h+4,22.6,90,METAL)
        if roof:self.rect(-h,h,52,90,'#344E5C')
        # The drum is a transparent side envelope. Its pocket rotates in the end view.
        self.rect(-14.8,14.8,-22,22,'#CEE4E1')
        self.rect(-14.8,-c['span']/2,-22,22,'#66AEA9')
        self.rect(c['span']/2,14.8,-22,22,'#66AEA9')
        for z in [-22.,22.]:self.line([(-14.8,z),(14.8,z)],TEAL,1.25)
        self.line([(-14.8,0),(14.8,0)],'#6DA6A9')
        for z in np.arange(9.5,54,2.3):self.line([(-h,z),(-h,z+1.2)],'#FFCA6A',1.4)
        for y in np.arange(-14,14,2.3):self.line([(y,-32),(y+1.3,-32)],'#71898C')
    def throat(self,c):
        self.rect(-33,33,-40,-22.5,'#E7EFF0')
        for sign,path in [(-1,c['left']),(1,c['right'])]:
            self.region([*path,(sign*32,52),(sign*32,-31),(sign*7,-31),(sign*7,-5),(path[0][0],-5)],METAL)
        self.d.ellipse((*self.xy(-22.5,22.5),*self.xy(22.5,-22.5)),fill='#183C49')
    def frame(self,pos,rot,angle,track):
        out=self.base.copy()
        self.d=ImageDraw.Draw(out)
        c=self.cfg
        co,si=math.cos(angle),math.sin(angle)
        if self.side:
            half=c['span']/2
            self.line([(-half,c['seat']*co),(half,c['seat']*co)],'#218D85',3)
        else:
            self.d.ellipse((*self.xy(-22,22),*self.xy(22,-22)),fill='#1B9F92')
            self.region([(x*co+z*si,z*co-x*si) for x,z in c['cut']],'#194651')
            self.d.ellipse((*self.xy(-4.3,4.3),*self.xy(4.3,-4.3)),fill='#125568')
            self.region([(x*co+z*si,z*co-x*si) for x,z in [(-2,6),(2,6),(0,10)]],'#F1FBF4')
            # End projection includes capsules with centers past the rail lip.
            pos=pos.copy()
            pos[pos[:,1]<-c['lane']/2,2]=150
        a=np.array(out)
        depth=np.full(a.shape[:2],-10000.,np.float32)
        draw_pills(self,pos,rot,depth,a)
        edge_shadow(depth,a)
        out=Image.fromarray(a)
        self.d=ImageDraw.Draw(out)
        if self.side:
            x0=-c['lane']/2
            v=self.xy(x0,c['lip_z'])
            self.d.ellipse((v[0]-7,v[1]-7,v[0]+7,v[1]+7),fill='#FFD374',outline=NAVY,width=2)
            for m in track[-41::4]:
                x,y=self.xy(*m[1:])
                self.d.ellipse((x-3,y-3,x+3,y+3),fill='#ED7458')
            cx,cy=self.xy(*pos[0,1:])
            axis=rot[0,1:,2]
            a,b=pos[0,1:]-axis*6.8,pos[0,1:]+axis*6.8
            self.line([a,b],'#FFF4DE',1.8)
            self.d.ellipse((cx-5,cy-5,cx+5,cy+5),fill='#FFF4DE')
            self.d.text(self.xy(-18,13.5),'LIP',font=font(14*S,'demi'),fill=NAVY,anchor='mm')
            self.d.text(self.xy(-21,-32),'EXIT',font=font(14*S,'demi'),fill=MUTED,anchor='rm')
        return Image.fromarray(cv2.resize(np.asarray(out),(self.w,self.h),interpolation=cv2.INTER_AREA))


class Run:
    def __init__(self,path):
        with np.load(path,allow_pickle=False) as data:
            self.c=json.loads(str(data['config']))
            self.row=json.loads(str(data['row']))
            self.t=data['time']
            self.pos=data['xyz'];self.rot=data['rot'];self.ang=data['angle']
            self.close=float(data['close_t'])
            self.freeze=(self.close,data['close_xyz'],data['close_rot'],float(data['close_ang']))
        self.stop=self.t[-1]
        self.views=[Projection(self.c,b) for b in (True,False)]
        self.at_lip=json.loads(self.row['at_close'])['0']
        self.at_close=self.angle(self.freeze[2])
        v=np.where(self.pos[:,0,2]<-32)[0]
        self.out=self.t[v[0]] if len(v) else math.inf
        self.pause=float(self.row['pause'])
        assert int(self.row['first_lip'])==0
        assert self.row['exits'] in ('0','')
    def angle(self,rot):
        return math.degrees(math.acos(min(1,abs(rot[0,1,2]))))
    def snapshot(self,t):
        if t is None:
            when,pos,rot,ang=self.freeze
            i=np.searchsorted(self.t,when)-1
        else:
            i=max(0,np.searchsorted(self.t,t+1e-8,side='right')-1)
            when,pos,rot,ang=self.t[i],self.pos[i],self.rot[i],self.ang[i]
        images=[v.frame(pos,rot,ang,self.pos[:i+1,0]) for v in self.views]
        return when,images,self.angle(rot)
    def action(self,t):
        if t>=self.stop-1e-8:return 'Drum stalled' if self.row['status']=='stall' else 'One capsule released'
        if t>=self.out:return 'Outlet crossed'
        if t>=self.close:return 'Drum turning'
        if t>=self.pause:return 'Loading pause'
        if t>=self.at_lip['tail']:return 'Tail past the lip'
        if t>=self.at_lip['center']:return 'Center past the lip'
        return 'Approaching the lip'
class Board:
    def __init__(self,folder):
        self.runs=[Run(next(folder.glob(k+'_*.npz'))) for k in ('control','candidate')]
        a,b=self.runs
        assert a.row['seed']==b.row['seed'] and a.c['pill']==b.c['pill']=='BH1'
        assert a.c['name']=='high' and b.c['name']=='G140'
        assert np.array_equal(a.pos[0],b.pos[0]) and np.array_equal(a.rot[0],b.rot[0])
        assert a.row['status']=='stall' and b.row['status']=='complete' and b.row['exits']=='0'
        self.next_time=max(r.stop for r in self.runs)
    def label(self,x,y,txt,n=18,color=NAVY,weight='regular',anchor='lm',limit=None):
        f=font(n,weight)
        if limit and f.getlength(txt)>limit:raise ValueError(txt)
        self.d.text((x,y),txt,font=f,fill=color,anchor=anchor)
    def panel(self,x,r,t):
        c=r.c
        a,images,angle=r.snapshot(t)
        detail=f"Cover gap {c['gap_z']:.2f} mm    ·    Lip height {c['lip_z']:g} mm    ·    Final slope {math.degrees(math.atan(c['toe_grade'])):.1f}°"
        self.label(x,131,'High cover' if c['name']=='high' else 'G140',26,NAVY,'bold')
        self.label(x,164,detail,18,MUTED,limit=713)
        event=('Seated' if int(r.row['seated']) else 'Unseated') if t is None else r.action(a)
        known=a>=r.stop-1e-8 or t is None
        col=(TEAL if c['name']=='G140' else RED) if known else NAVY
        self.label(x+720,131,event,22,col,'demi','rm')
        self.label(x,202,'Side view',18,MUTED,'demi')
        self.label(x+476,202,'Drum shown transparent',16,MUTED,'regular','rm')
        self.label(x+492,202,'End view',18,MUTED,'demi')
        self.label(x+720,202,f'{a:.3f} s',16,MUTED,'mono','rm')
        self.page.paste(images[0],(x,223))
        self.page.paste(images[1],(x+492,223))
        box=x+492
        self.d.rounded_rectangle((box,608,box+230,815),radius=12,fill='#E5EDEE')
        self.label(box+14,632,'Coral capsule',18,RED,'demi')
        self.label(box+14,660,'To shaft',16,MUTED)
        self.label(box+214,659,f'{angle:.1f}°',23,NAVY,'bold','rm')
        self.d.line((box+13,683,box+217,683),fill='#B8CDD3')
        lip=r.at_lip
        labels=[('Lip time',f"{lip['center']:.3f} s" if a>=lip['center'] else '–'),
                ('At lip',f"{lip['shaft']:.1f}°" if a>=lip['center'] else '–'),
                ('At closure',f'{r.at_close:.1f}°' if a>=r.close else '–'),
                ('Exit time',f'{r.out:.3f} s' if a>=r.out else 'None' if a>=r.stop-1e-8 else '–')]
        for j,(tag,v) in enumerate(labels):
            yy=704+29*j
            self.label(box+14,yy,tag,16,MUTED)
            self.label(box+214,yy,v,16,NAVY,'mono','rm')
        if a>=r.close:
            note='Two capsules tipped across the pocket.' if c['name']=='high' else 'The coral capsule seated below the blue one.'
        elif a>=lip['center']:note='The center of the coral capsule crossed the lip.'
        else:note='The coral capsule approaches from the left.'
        self.label(x,844,note,20,NAVY,'demi',limit=715)
    def picture(self,t):
        self.page=Image.new('RGB',(W,H),PAPER)
        self.d=ImageDraw.Draw(self.page)
        self.d.rectangle((0,0,W,94),fill=NAVY)
        self.label(32,32,'From the groove to the drum',33,'white','bold')
        self.label(32,72,'BH1    /    21.22 × 7.47 mm    ·    16 rigid capsules    ·    H22 drum    ·    Seed 8202    ·    Playback at 0.2×',18,'#BFD9D8')
        tag='CLOSURE PAUSED' if t is None else 'SELECTED SIMULATION'
        self.label(W-30,33,tag,16,'#C6EEEA','demi','rm')
        self.label(W-30,70,'At the start of rotation' if t is None else f'{t:.2f} s',22,'white','demi','rm')
        a=self.runs[0].close if t is None else t
        self.d.rectangle((0,94,round(W*a/self.next_time),98),fill='#1DA599')
        self.d.line((772,117,772,856),fill='#D2DDDF',width=2)
        for r,x in zip(self.runs,[32,790]):self.panel(x,r,t)
        self.d.line((32,870,W-32,870),fill='#D2DDDF',width=2)
        for x,swatch,txt in [(32,'#FC705C','First capsule'),(204,'#72C8FF','Second capsule'),(402,'#1B9F92','Drum'),(519,'#FFCA6A','Lip plane')]:
            self.d.rounded_rectangle((x,886,x+18,904),4,fill=swatch)
            self.label(x+26,895,txt,17,NAVY,'demi')
        self.label(32,927,'Colors follow the same two capsules in both runs.',17,MUTED)
        self.label(W-32,895,'Angles are measured from the drum shaft. The end view shows centers past the lip.',17,MUTED,'regular','rm')
        self.label(W-32,927,'One matched example. Real feed reliability and damage risk remain untested.',17,NAVY,'demi','rm')
        return self.page
    def write(self,target):
        if target.exists():raise FileExistsError(target)
        close=max(r.close for r in self.runs)
        times=[round(i/100,2) for i in range(8,math.ceil(100*self.next_time))]
        i=np.searchsorted(times,close)
        sequence=[(t,1) for t in times]
        sequence.insert(i,(None,40))
        sequence.append((self.next_time,46))
        sequence[0]=(times[0],12)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','20','-i','-','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','18',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
            for t,repeats in sequence:
                raw=self.picture(t).tobytes()
                for _ in range(repeats):p.stdin.write(raw)
            p.stdin.close()
            if p.wait():raise RuntimeError('ffmpeg failed')
        cap=cv2.VideoCapture(str(target))
        n=0
        while True:
            ok,frame=cap.read()
            if not ok:break
            assert frame.shape==(H,W,3)
            n+=1
        assert n==sum(k for _,k in sequence)
        print(target,n,'decoded frames',n/20,'s',flush=True)

if __name__=='__main__':
    b=Board(Path(sys.argv[1]))
    f=HERE/f"handoff_bh1_s8202_{datetime.now():%y%m%d_%H%M}"
    if f.with_suffix('.png').exists():raise FileExistsError(f)
    b.picture(None).save(f.with_suffix('.png'))
    print(f,flush=True)
    b.write(f.with_suffix('.mp4'))

"""Two orthographic projections reconstructed from discrete element traces.
Uses the project's earlier handoff camera and software rasterizer.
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
def vertices(cfg):
    r=cfg['diameter']*.5
    h=cfg['length']*.5-r
    return np.asarray([[r*math.cos(b)*math.cos(a),r*math.cos(b)*math.sin(a),s*(h+r*math.sin(b))]
        for s in (-1,1) for b in np.linspace(0,math.pi/2,7) for a in np.linspace(0,2*math.pi,24,endpoint=False)])
cv2.setNumThreads(1)
S=2
W,H=1544,920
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
        self.focus=0; self.follower=1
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
    def __init__(self,label,step):
        import csv
        config=json.loads((HERE.parent/'input/fresh_261230_1114.json').read_text())
        self.c=config['configs']['G140-L04']['size00']
        self.rows=[x for x in csv.DictReader((HERE.parent/'results/confirmation_261230_1114.csv').open()) if x['design']=='G140-L04' and x['pill']=='size00' and x['seed']=='97513' and float(x['us'])==step]
        self.step=step
        self.frames=np.loadtxt(HERE/f'trace_{label}_261230_1118.csv',delimiter=',')
        self.views=[Projection(self.c,b) for b in (True,False)]
        self.stop=float(self.rows[-1]['end_s'])
        self.stall=self.rows[-1]['status']=='stall'
        self.tlip=float(self.rows[0]['time_lip_s'])
        self.close=float(self.rows[0]['closure_s'])
        self.xyz=self.frames[:,2:].reshape(len(self.frames),-1,6)
        self.angles=np.degrees(np.arccos(np.clip(np.abs(self.xyz[:,0,4]),0,1)))
        self.approach=self.angles[266]
        self.exits=np.where((self.xyz[:,:,2]<=-32).any(axis=0))[0]
        self.events=[self.frames[np.where(self.xyz[:,i,2]<=-32)[0][0],0] for i in self.exits]
        assert np.allclose(self.frames[:,0],np.arange(len(self.frames))*.005)
        print(self.step,self.close,self.approach,self.stop,self.events)
    def render(self,t):
        i=min(round(t/.005),len(self.frames)-1)
        when=self.frames[i,0]
        pos=self.xyz[i,:,:3].copy()
        pos[pos[:,2]<=-32,2]=160
        u=self.xyz[i,:,3:]
        perp=np.cross(u,np.eye(3)[np.argmin(abs(u),axis=1)])
        perp/=np.linalg.norm(perp,axis=1)[:,None]
        rot=np.stack([perp,np.cross(u,perp),u],axis=2)
        if self.stall and hasattr(self,'locked'):return self.locked
        images=[v.frame(pos,rot,self.frames[i,1],[]) for v in self.views]
        data=when,images,self.angles[i]
        if self.stall and i==len(self.frames)-1:self.locked=data
        return data

class Board:
    def __init__(self):
        self.runs=[Run('full',25),Run('half',12.5)]
        assert np.array_equal(*[r.frames[0] for r in self.runs])
        assert self.runs[1].stall and len(self.runs[0].events)==2
        self.next_time=5.200325
    def label(self,x,y,txt,n=18,color=NAVY,weight='regular',anchor='lm',limit=None):
        f=font(n,weight)
        if limit and f.getlength(txt)>limit:raise ValueError(txt)
        self.d.text((x,y),txt,font=f,fill=color,anchor=anchor)
    def panel(self,x,r,t,paused):
        a,images,ang=r.render(t)
        stall=r.stall and t>=r.stop
        count=sum(a>=e for e in r.events)
        red=r.stall
        event=('Stall  ·  last pose' if stall else 'No capsule seated' if red else 'Capsule seated') if paused or stall else ('Two released' if count==2 else 'One released' if count==1 else 'Drum turning' if t>=r.close else 'Loading')
        self.label(x,131,f'{r.step:g} µs step',26,NAVY,'bold')
        self.label(x+720,131,event,22,RED if stall or (paused and red) else TEAL,'demi','rm')
        self.label(x,163,'Side view     /     transparent drum',17,MUTED,'demi')
        self.label(x+492,163,'End view',17,MUTED,'demi')
        self.label(x+720,163,f'{a:.3f} s',16,MUTED,'mono','rm')
        self.page.paste(images[0],(x,185))
        self.page.paste(images[1],(x+492,185))
        box=x+492
        self.d.rounded_rectangle((box,569,box+230,777),radius=12,fill='#E5EDEE')
        self.label(box+14,595,'Capsules out',18,NAVY,'demi')
        self.label(box+214,595,str(count),24,TEAL,'bold','rm')
        self.d.line((box+13,622,box+217,622),fill='#B8CDD3')
        fields=[('Coral to shaft',f'{ang:.1f}°' if not count else 'out'),('Lip crossing',f'{r.tlip:.3f} s' if a>=r.tlip else '–'),('At 1.330 s',f'{r.approach:.1f}°' if a>=1.33 else '–'),('Stalls',str(int(stall)))]
        for j,(tag,v) in enumerate(fields):
            yy=648+33*j
            self.label(box+14,yy,tag,17,MUTED)
            self.label(box+214,yy,v,17,NAVY,'mono','rm')
        if stall:note='The drum stalled on the first request.'
        elif paused or t>=1.33:note='The coral capsule tipped up across the pocket.' if red else 'The coral capsule lay flat in the pocket.'
        elif t>=r.tlip:note='The coral capsule crossed the lip first.'
        else:note='The same pile feeds the same groove.'
        if count==1:note='The coral capsule cleared the outlet.'
        if count==2:note='The blue capsule followed on the second request.'
        self.label(x,811,note,20,NAVY,'demi',limit=715)
    def picture(self,t,paused=False):
        self.page=Image.new('RGB',(W,H),PAPER)
        self.d=ImageDraw.Draw(self.page)
        self.d.rectangle((0,0,W,94),fill=NAVY)
        self.label(32,32,'Same starting pile, different outcome',33,'white','bold')
        self.label(32,72,'G140-L04    /    Size 00    ·    16 capsules    ·    Seed 97513    ·    Playback at 0.4×',18,'#BFD9D8')
        tag='PAUSED' if paused else 'DISCRETE ELEMENT SIMULATION'
        self.label(W-30,33,tag,16,'#C6EEEA','demi','rm')
        self.label(W-30,70,'Just before the first turn' if paused else f'{t:.2f} s',22,'white','demi','rm')
        a=t
        self.d.rectangle((0,94,round(W*a/self.next_time),98),fill='#1DA599')
        self.d.line((772,117,772,832),fill='#D2DDDF',width=2)
        for r,x in zip(self.runs,[32,790]):self.panel(x,r,t,paused)
        self.d.line((32,838,W-32,838),fill='#D2DDDF',width=2)
        for x,swatch,txt in [(32,'#FC705C','Capsule 0'),(204,'#72C8FF','Capsule 1'),(402,'#1B9F92','Drum'),(519,'#FFCA6A','Lip plane')]:
            self.d.rounded_rectangle((x,854,x+18,872),4,fill=swatch)
            self.label(x+26,863,txt,17,NAVY,'demi')
        self.label(32,895,'Colors follow the same two capsules in both runs.',17,MUTED)
        self.label(W-32,863,'Angles are measured from the drum shaft. The end view shows centers past the lip.',17,MUTED,'regular','rm')
        self.label(W-32,895,'One matched example. Real feed reliability and damage risk remain untested.',17,NAVY,'demi','rm')
        return self.page
    def write(self,target):
        sequence=[(round(i/100,3),1) for i in range(0,521,2)]
        sequence.insert(67,(1.33,49))
        sequence.append((self.next_time,40))
        sequence[0]=(0.,12)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r','20','-i','-','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','18',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
            for t,repeats in sequence:
                raw=self.picture(t, t==1.33).tobytes()
                for _ in range(repeats):p.stdin.write(raw)
            p.stdin.close()
            if p.wait():raise RuntimeError('ffmpeg failed')
        cap=cv2.VideoCapture(str(target),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
        n=0
        while cap.read()[0]:n+=1
        assert n==sum(v for _,v in sequence),n
        print(target,n)
if __name__=='__main__':
    c=Board()
    name=HERE/datetime.now().strftime('step_comparison_%y%m%d_%H%M')
    c.picture(1.33,True).save(name.with_suffix('.png'))
    c.write(name.with_suffix('.mp4'))

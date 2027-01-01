"""Animate two 16-capsule traces. Drawing coordinates are orthographic. All moving objects use logged positions."""
from capture_261231_1436 import *
import cv2
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from datetime import datetime
from scipy.spatial import ConvexHull
cv2.setNumThreads(1)
p=select('BI1',155502)
raw=np.load(path(p));rows=json.loads(str(raw['rows']))
W,H=1800,1136
def color(h):return tuple(bytes.fromhex(h))
navy=color('0E3047');gray=color('486779');bg=color('F4F8FA');pale=color('DCE9EF');muted=color('A7BFCC');white=(255,)*3
teal=color('006A63');sea=color('46DAC0');blue=color('2458A7');light=color('B8D8F2');violet=color('A54769')
gold=color('FFB73B');rust=color('954A04');mint=color('43E6AE');green=color('006948')
aa=cv2.LINE_AA
def point(a,b):return int(round(a)),int(round(b))
def line(im,a,b,c,w=1):cv2.line(im,point(*a),point(*b),c,w,aa)
def fill(im,a,b,c):cv2.rectangle(im,point(*a),point(*b),c,-1)
def hull(im,pts,fc,ec,w=1):
    a=cv2.convexHull(np.rint(pts).astype('int32'))
    if fc:cv2.fillConvexPoly(im,a,fc,aa)
    if ec:cv2.polylines(im,[a],True,ec,w,aa)
@lru_cache(None)
def font(size,weight):
    f=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if weight else 'Arial.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if weight else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(f),size)
@lru_cache(2800)
def textimg(s,size,c,b):
    f=font(size,b);x,y,u,v=f.getbbox(s);patch=Image.new('L',(u-x+2,v-y+2),0)
    ImageDraw.Draw(patch).text((1-x,1-y),s,fill=255,font=f)
    mask=np.asarray(patch,dtype=np.uint16)[:,:,None]
    return np.array(c,dtype=np.uint16)*mask,255-mask
def txt(im,x,y,s,size=22,c=navy,b=False,anchor='l'):
    fg,bgmask=textimg(str(s),size,c,b);h,w=fg.shape[:2]
    x=int(x-(w//2 if anchor=='m' else w if anchor=='r' else 0));y=int(y-h//2)
    assert x>=0 and x+w<=W and y>=0 and y+h<=H,(s,x,y,w,h)
    dest=im[y:y+h,x:x+w];dest[:]=((dest*bgmask+fg+128)>>8).astype('uint8')
alpha=np.linspace(0,np.pi*2,32)
C=np.c_[np.cos(alpha),np.sin(alpha)]
class Side:
    def __init__(self,i):
        self.i=i;arm=[SLIM,WALK][i];self.j=20+890*i
        self.data=raw[['prior','walk'][i]]
        self.q=self.data[:,2:-8].reshape(-1,16,6)
        self.parts=shape(arm,'H24')
        self.out=(self.q[:,:,2]<=-32)
        self.active=(self.q[:,:,1]<-21.675)&(self.q[:,:,2]<44)
        self.wings=[s for s in self.parts if s['role']=='vee_wing']
        self.fingers={}
        for m in (1,2):
            obj=[np.asarray(t['vertices']) for t in self.parts if t['role']=='capped_v' and t['move']==m]
            self.fingers[m]=np.vstack([v[(np.abs(v[:,0])<1.401)&(v[:,2]>5),1:] for v in obj])
        self.cross={o['id']:np.array(o['vertices']) for o in self.parts if o.get('rotor')}
        self.bursts=(np.linalg.norm(self.data[:,-4:-2],axis=1)>1e-7)
        self.pulse_n=np.cumsum(self.bursts&~np.r_[False,self.bursts[:-1]])
        self.cols=[(self.j+370,775,3.84),(self.j+666,843,6.14)]
        assert self.out[-1].sum()==sum(r['drops']for r in rows[i])
        assert self.pulse_n[-1]==rows[i][-1]['bursts']
    def project(self,v,front=False):
        x,y,s=self.cols[int(front)]
        return np.c_[x+v[:,0 if front else 1]*s,y-v[:,2]*s]
    def static(self,im):
        j=self.j;fill(im,(j,110),(j+870,874),bg);fill(im,(j,110),(j+870,168),teal if self.i else navy)
        txt(im,j+18,140,['A   Synchronized rails and shelf','B   Staggered rails and alternating shelf'][self.i],29,white,True)
        txt(im,j+216,194,'SIDE VIEW   /   FEED TO THE RIGHT',18,gray,True,'m')
        txt(im,j+666,194,'END VIEW   /   MAGNIFIED',18,gray,True,'m')
        line(im,(j+471,190),(j+471,861),muted)
        for o in self.parts:
            k=o['id'];v=np.array(o['vertices'])
            if k in [12,13,14,36,37,38,48,49,50,53,54,55,56,57,58,59,62,65,66,67]:
                if k in (14,38):v[:,2]=np.minimum(144,v[:,2])
                hull(im,self.project(v),pale,gray)
            if k in [68,94,51,52]:
                v[:,0]=np.clip(v[:,0],-20,20)
                hull(im,self.project(v,True),pale,gray)
        for a in [17,19,21,23]:
            line(im,(j+666-6.14*15,302),(j+666+6.14*15,302),muted)
        txt(im,j+667,247,'30 mm neck',20,gray,True,'m')
        txt(im,j+667,278,'12 mm V opening',20,gray,True,'m')
        y=843-44*6.14
        for u in range(-100,100,10):line(im,(j+666+u,y),(j+671+u,y),blue)
        txt(im,j+803,y,'44 mm',16,blue,True,'m')
        txt(im,j+304,813,'Drum',17,gray,True,'r')
        txt(im,j+667,856,'Shelf and stair zone',18,gray,True,'m')
        for f in (0,1):
            x,y,s=self.cols[f]
            if f:
                line(im,(x-s*16,y),(x+s*16,y),gray,2)
        fill(im,(j,879),(j+870,947),pale)
        txt(im,j+20,914,'Stairs',22,gray,True);txt(im,j+195,914,'Pulses',22,gray,True)
        txt(im,j+384,914,'Exits',22,gray,True)
        txt(im,j+566,914,'Turn',22,gray,True)
    def rotor(self,im,angle):
        # Section through the rotation axis. Each collision piece is extruded along Y.
        ca,sa=np.cos(angle),np.sin(angle);x,y,s=self.cols[0]
        for k,v in self.cross.items():
            if k in (125,129):low,high=-22,22
            else:
                t=v[::2][:,[0,2]]
                t=cv2.convexHull(t.astype(np.float32)).reshape(-1,2)
                p=t@np.array([[ca,-sa],[sa,ca]])
                q=np.roll(p,-1,axis=0);use=(p[:,0]<0)!=(q[:,0]<0)
                if not use.any():continue
                p,q=p[use],q[use]
                z=p[:,1]-p[:,0]*(q[:,1]-p[:,1])/(q[:,0]-p[:,0])
                low,high=min(z),max(z)
            fill(im,(x+s*v[:,1].min(),y-s*high),(x+s*v[:,1].max(),y-s*low),gray)
        line(im,(x-63,y),(x+63,y),navy)
    def mobile(self,im,idx):
        row=self.data[idx];motion=row[-8:].reshape(4,2)
        self.rotor(im,row[1])
        for m in (2,1):
            x,y,s=self.cols[0]
            f=self.fingers[m]+motion[m-1]
            top=np.c_[x+s*f[:,0],y-s*f[:,1]]
            z=y-s*(4.2+motion[m-1,1])
            profile=np.rint([*(top.tolist()),[top[-1,0],z],[top[0,0],z]]).astype(np.int32)
            if m==2:cv2.fillPoly(im,[profile],light,aa)
            cv2.polylines(im,[profile],True,[blue,violet][m-1],2,aa)
            obj=next(o for o in self.parts if o['role']=='capped_v' and o['move']==m and max(t[1]for t in o['vertices'])>-25)
            hull(im,self.project(np.array(obj['vertices'])+[0,*motion[m-1]],True),light,[blue,violet][m-1],2)
        outlines=[]
        for o in self.wings:
            v=np.asarray(o['vertices'])+[0,*motion[o['move']-1]]
            hull(im,self.project(v,True),teal,navy,2)
            proj=self.project(v)
            if o==self.wings[0]:hull(im,proj,pale,None)
            outlines.append(proj)
        q=self.q[idx]
        for k in (0,1):
            originX,Y,s=self.cols[k]
            order=sorted(np.argsort(-q[:,1] if k else q[:,0]),key=lambda i:i in [5,7])
            for i in order:
                a=q[i]
                if self.out[idx,i] or (k and (a[1]>=-21.675 or a[2]>86)):continue
                radius=p['diameter']*.5;h=p['length']*.5-radius
                u=np.array([a[0 if k else 1],-a[2]])*s+[originX,Y]
                v=np.array([a[3 if k else 4],-a[5]])*h*s
                cloud=np.vstack((C*radius*s+(u+v),C*radius*s+(u-v)))
                fc,ec=([gold,rust] if i==5 else [mint,green]if i==7 else [muted,gray])
                hull(im,cloud,fc,ec,2 if i in (5,7) else 1)
                if i in [5,7]:txt(im,*u,i,20 if k else 16,navy,True,'m')
        for a in outlines:hull(im,a,None,teal,2)
        j=self.j
        txt(im,j+848,140,'PULSE ON' if self.bursts[idx] else 'Shelf idle',20,sea if self.bursts[idx]else white,True,'r')
        for x,n in zip([123,306,475],[self.active[idx].sum(),self.pulse_n[idx],self.out[idx].sum()]):
            txt(im,j+x,911,n,35,navy,True,'m')
        for a,r in enumerate(rows[self.i]):
            x=j+637+28*a;t=row[0]
            fc=teal if r['drops'] else rust
            if t<r['end_s'] and idx!=len(self.data)-1:fc=gray if t>=r['start_s'] else muted
            fill(im,(x-11,895),(x+11,930),fc)
            txt(im,x,912,a+1,17,white if fc!=muted else navy,True,'m')
old,new=Side(0),Side(1)
template=np.full((H,W,3),255,np.uint8)
fill(template,(0,0),(W,96),navy)
txt(template,30,32,'One 16-capsule fill  /  Can alternating motion keep the stairs supplied?',34,white,True)
txt(template,30,73,'Selected simulation   •   BI1 23.06 × 8.34 mm   •   Seed 155502   •   18 Hz   •   No shaker   •   Ideal count sensor and clutch',21,sea)
old.static(template);new.static(template)
def draw(k,speed):
    im=template.copy()
    for obj in [old,new]:obj.mobile(im,min(k,len(obj.data)-1))
    txt(im,W-38,33,f'{k/200:.3f} s',32,white,True,'r')
    txt(im,W-38,72,speed,19,sea,True,'r')
    if k<74:msg='Both bottles start with the same 16 capsules. The first capsule reaches both staircases.'
    elif k<220:msg='Watch gold capsule 5 settle across the shelf. In B the teeth are offset by half a pitch and orbit in opposition.'
    elif k<351:msg='In B the wings move in opposite directions during each pulse. Capsule 5 tips through the opening.'
    elif k<601:msg='Green capsule 7 follows, passes 5, and travels toward the drum. On the left both capsules stay on the shelf.'
    elif k<910:msg='The drum seats capsule 7 in B. In A the staircase is empty even as the shelf keeps pulsing.'
    elif k<1550:msg='A long blockage persists on the left. On the right a queue forms below the shelf and the clutch disengages.'
    elif k<2450:msg='B releases five capsules across the first five turns. The remaining three on the stairs fall back toward the rear.'
    elif k<3677:msg='Three capsules keep B above its pulse threshold of two, even though none is reaching the drum.'
    else:msg='The left shelf finally releases capsule 5. It arrives too late to dispense. A delivered 1 of 8 and B delivered 5 of 8.'
    fill(im,(23,958),(1777,963),pale);fill(im,(23,958),(23+1754*k/4008,963),teal)
    txt(im,30,998,msg,24,navy,True)
    txt(im,30,1047,'Numbers 5 and 7 mark the same capsules in both runs. Side outlines show the two shelf wings. Overlaps can occur in projection.',20,gray)
    txt(im,30,1085,'Stair count uses centers below 44 mm upstream of the ramp. Turn markers use green for one exit and brown for an empty turn.',20,gray)
    txt(im,30,1118,'The end view is cropped to the feeder. The drum is shown in section. This is one selected example and still requires physical testing.',19,gray)
    return im
if __name__=='__main__':
    tag=datetime.now().strftime('%y%m%d_%H%M')
    print(tag,flush=True)
    for k in [0,250,457,740,3400,4008]:
        im=draw(k,'4× slower' if k<520 else 'Real time')
        Image.fromarray(im).resize((1050,663)).save(here/f'proof{k}_{tag}.png')
        if k==457:Image.fromarray(im).save(here/f'walking_{tag}.png')
    if '--video' in sys.argv:
        dest=here/f'walking_{tag}.mp4'
        cmd=['ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','50','-i','-','-pix_fmt','yuv420p','-vcodec','libx264','-threads','2','-crf','17','-preset','veryfast','-movflags','+faststart',str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
            for k in [*range(520),*range(520,4009,4)]:
                duration=75 if k==0 else 125 if k==4008 else 1
                arr=draw(k,'4× slower' if k<520 else 'Real time')
                if duration>1:arr=draw(k,'Paused')
                payload=arr.tobytes()
                for _ in range(duration):pipe.stdin.write(payload)
            pipe.stdin.close()
            if pipe.wait():raise RuntimeError('encoder failed')

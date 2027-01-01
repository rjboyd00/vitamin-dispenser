"""Animate two 16-capsule traces. Drawing coordinates are orthographic. All moving objects use logged positions."""
from pitch_capture_261231_1443 import *
import cv2
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from datetime import datetime
from scipy.spatial import ConvexHull
cv2.setNumThreads(1)
raw=np.load(dest);rows=json.loads(str(raw['rows']))
W,H=1800,1136
def color(h):return tuple(bytes.fromhex(h))
navy=color('0E3047');gray=color('486779');bg=color('F4F8FA');pale=color('DCE9EF');muted=color('A7BFCC');white=(255,)*3
teal=color('006A63');sea=color('46DAC0');blue=color('1557CE');light=color('B8D8F2');violet=color('CD265A')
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
        self.i=i;arm=[ZERO,SHIFT][i];self.j=20+890*i
        self.data=raw[['prior','walk'][i]]
        self.q=self.data[:,2:-8].reshape(-1,16,6)
        self.parts=shape(arm,'H24')
        self.out=(self.q[:,:,2]<=-32)
        self.active=(self.q[:,:,1]<-21.675)&(self.q[:,:,2]<44)
        self.wings=[s for s in self.parts if s['role']=='vee_wing']
        self.fingers={};self.rails={};self.edges=verify(arm)
        for m in (1,2):
            obj=[np.asarray(t['vertices']) for t in self.parts if t['role']=='capped_v' and t['move']==m]
            self.rails[m]=np.vstack(obj)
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
    def neutral(self,im):
        # The two true inner profiles at zero displacement, separated vertically for comparison.
        x=self.j+356;scale=4.08
        left,right=self.edges
        center=(left[0]+left[-1])/2
        fill(im,(x-105,219),(x+105,414),white)
        txt(im,x,240,'NEUTRAL CUTS',17,gray,True,'m')
        for m,base,c in [(1,288,blue),(2,349,violet)]:
            f=self.fingers[m];u=x+(f[:,0]-center)*scale;y=base-(f[:,1]-24)*scale
            cv2.polylines(im,[np.rint(np.c_[u,y]).astype('int32')],False,c,3,aa)
            k=8
            line(im,(u[k],y[k]),(u[k],318),gray,1)
            cv2.circle(im,point(u[k],y[k]),4,navy,-1,aa)
        x1=x+(left[4]-center)*scale;x2=x+(right[4]-center)*scale
        if self.i:
            cv2.arrowedLine(im,point(x1,318),point(x2,318),navy,2,aa,tipLength=.29)
        else:cv2.circle(im,point(x1,318),3,navy,-1,aa)
        delta=left[4]-right[4]
        txt(im,x,390,('%.2f mm' % delta) if delta else '0 mm',24,navy,True,'m')
    def static(self,im):
        j=self.j;fill(im,(j,110),(j+870,874),bg);fill(im,(j,110),(j+870,168),teal if self.i else navy)
        txt(im,j+18,140,['A   Aligned cuts   /   0% of pitch','B   Offset cuts   /   75% of pitch'][self.i],29,white,True)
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
        line(im,(j+666-6.14*15,302),(j+666+6.14*15,302),muted)
        txt(im,j+667,247,'30 mm neck',20,gray,True,'m')
        txt(im,j+667,278,'12 mm V opening',20,gray,True,'m')
        y=843-44*6.14
        for u in range(-100,100,10):line(im,(j+666+u,y),(j+671+u,y),blue)
        txt(im,j+803,y,'44 mm',16,blue,True,'m')
        txt(im,j+280,813,'Drum',17,gray,True,'r')
        txt(im,j+667,856,'Shelf and stair zone',18,gray,True,'m')
        for f in (0,1):
            x,y,s=self.cols[f]
            if f:
                line(im,(x-s*16,y),(x+s*16,y),gray,2)
        self.neutral(im)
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
            cv2.polylines(im,[profile[:-2]],False,[blue,violet][m-1],3,aa)
            hull(im,self.project(self.rails[m]+[0,*motion[m-1]],True),[light,color('F8C0D6')][m-1],[blue,violet][m-1],3)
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
            order=sorted(np.argsort(-q[:,1] if k else q[:,0]),key=lambda i:2 if i==8 else int(i==7))
            for i in order:
                a=q[i]
                if self.out[idx,i] or (k and (a[1]>=-12.675 or a[2]>86)):continue
                radius=p['diameter']*.5;h=p['length']*.5-radius
                u=np.array([a[0 if k else 1],-a[2]])*s+[originX,Y]
                v=np.array([a[3 if k else 4],-a[5]])*h*s
                cloud=np.vstack((C*radius*s+(u+v),C*radius*s+(u-v)))
                fc,ec=([gold,rust] if i==8 else [mint,green]if i==7 else [muted,gray])
                hull(im,cloud,fc,ec,2 if i in (8,7) else 1)
                if i in [8,7]:txt(im,*u,i,20 if k else 16,navy,True,'m')
        for a in outlines:hull(im,a,None,teal,2)
        j=self.j
        angle=np.degrees(np.arcsin(np.clip(abs(q[8,5]),0,1)))
        txt(im,j+26,819,'Capsule 8 tilt',19,rust,True)
        txt(im,j+211,819,f'{angle:.0f}°',25,rust,True,'r')
        txt(im,j+26,851,'from horizontal',17,gray)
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
txt(template,30,32,'Does shifting one rail’s teeth change how the capsules feed?',34,white,True)
txt(template,30,73,'Selected 16-capsule simulation   •   BI1 23.06 × 8.34 mm   •   Seed 155614   •   8 pitches   •   Opposing rails at 18 Hz   •   No shaker',21,sea)
old.static(template);new.static(template)
def draw(k,speed):
    im=template.copy()
    for obj in [old,new]:obj.mobile(im,min(k,len(obj.data)-1))
    txt(im,W-38,33,f'{k/200:.3f} s',32,white,True,'r')
    txt(im,W-38,72,speed,19,sea,True,'r')
    if k<520:msg='Both runs start with identical capsule positions. Only the tooth pattern on the pink rail changes.'
    elif k<1120:msg='The rails move in opposite directions. Shelf pulses can start with two or fewer capsules on the stairs.'
    elif k<1575:msg='Both drums release the same first three capsules. Follow gold capsule 8 on the left.'
    elif k<1704:msg='In A, capsule 8 approaches the lip. In B, that same capsule is still above the stairs.'
    elif k<1920:msg='The rear of capsule 8 lifts as its nose reaches the entrance in A. Watch its tilt increase.'
    elif k<2393:msg='Green capsule 7 crowds the entrance in A. In B, the next capsules continue to advance.'
    elif k<2620:msg='Both drums have made five releases. The next three turns reveal the difference.'
    elif k<3050:msg='In A, capsule 8 stays tilted about 44° above horizontal and misses the pocket. In B, capsule 13 exits on turn 6.'
    elif k<3530:msg='Ten capsules are in the stair zone in A. The blockage is at the entrance to the drum. In B, capsule 3 exits on turn 7.'
    elif k<3900:msg='Watch green capsule 7 in B. It reaches the pocket on the last turn while capsule 8 still blocks the entrance in A.'
    else:msg='A delivered 5 of 8. B delivered 8 of 8. This selected example cannot establish a success rate.'
    fill(im,(23,958),(1777,963),pale);fill(im,(23,958),(23+1754*k/4007,963),teal)
    txt(im,30,998,msg,24,navy,True)
    txt(im,30,1047,'Gold 8 and green 7 track the same two capsules. The end view stops at the drum lip. The drum is shown in section. Projected shapes can overlap.',20,gray)
    txt(im,30,1085,'The stair count uses centers below 44 mm upstream of the ramp. A green turn had one exit. A brown turn was empty. Insets show the rails at rest.',20,gray)
    txt(im,30,1118,'Both models use the same ideal sensor and clutch rule. Actual pulse times depend on stair occupancy. Physical validation is still needed.',19,gray)
    return im
def playback(k):
    return '4× slower' if 1520<=k<2040 else 'Real time'
if __name__=='__main__':
    tag=datetime.now().strftime('%y%m%d_%H%M')
    print(tag,flush=True)
    assert len(old.data)==len(new.data)==4008
    for k in [0,1633,1740,1910,2590,3200,4007]:
        im=draw(k,playback(k))
        Image.fromarray(im).resize((1050,663)).save(here/f'offsetproof{k}_{tag}.png')
        if k==3200:Image.fromarray(im).save(here/f'offset_rails_{tag}.png')
    if '--video' in sys.argv:
        dest=here/f'offset_rails_{tag}.mp4'
        cmd=['ffmpeg','-filter_threads','1','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','50','-i','-','-pix_fmt','yuv420p','-vcodec','libx264','-threads','2','-crf','17','-preset','veryfast','-movflags','+faststart',str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
            for k in [*range(0,1520,4),*range(1520,2040),*range(2040,4007,4),4007]:
                duration=75 if k==0 else 125 if k==4007 else 1
                arr=draw(k,playback(k))
                if duration>1:arr=draw(k,'Paused')
                payload=arr.tobytes()
                for _ in range(duration):pipe.stdin.write(payload)
            pipe.stdin.close()
            if pipe.wait():raise RuntimeError('encoder failed')

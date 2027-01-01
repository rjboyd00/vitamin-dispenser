"""Animate two 16-capsule traces. Drawing coordinates are orthographic. All moving objects use logged positions."""
from reversal_capture_261231_1502 import *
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
    def static(self,im):
        j=self.j
        fill(im,(j,110),(j+870,874),bg)
        fill(im,(j,110),(j+870,168),teal if self.i else navy)
        txt(im,j+18,140,['A   Original teeth','B   Reversed teeth'][self.i],29,white,True)
        txt(im,j+216,194,'SIDE VIEW   /   FEED TO THE RIGHT',18,gray,True,'m')
        txt(im,j+666,194,'CLOSE-UP   /   DRUM ENTRANCE',18,gray,True,'m')
        line(im,(j+471,190),(j+471,861),muted)
        txt(im,j+667,682,'MOVING RAILS   /   INNER EDGES',18,gray,True,'m')
        txt(im,j+667,850,'5.68 mm pitch   •   1.42 mm offset',20,gray,True,'m')
        fill(im,(j+487,706),(j+855,827),white)
        txt(im,j+270,813,'Drum',17,gray,True,'r')
        fill(im,(j,879),(j+870,947),pale)
        txt(im,j+20,914,'Stairs',22,gray,True)
        txt(im,j+195,914,'Pulses',22,gray,True)
        txt(im,j+384,914,'Exits',22,gray,True)
        txt(im,j+566,914,'Turn',22,gray,True)
        self.views=[]
        for w,h,x,y,s in [(454,651,362,562,3.84),(364,432,219,362,8.9)]:
            base=np.full((h,w,3),bg,np.uint8)
            for o in self.parts:
                k=o['id'];v=np.array(o['vertices'])
                if k in [12,13,14,36,37,38,48,49,50,53,54,55,56,57,58,59,62,65,66,67]:
                    if k in (14,38):v[:,2]=np.minimum(144,v[:,2])
                    hull(base,np.c_[x+s*v[:,1],y-s*v[:,2]],pale,gray)
            self.views.append((base,x,y,s))
    def rotor(self,im,angle,x,y,s):
        ca,sa=np.cos(angle),np.sin(angle)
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
        line(im,(x-s*16,y),(x+s*16,y),navy)
    def mobile(self,im,idx):
        j=self.j; row=self.data[idx];motion=row[-8:].reshape(4,2)
        for m,base in [(1,746),(2,792)]:
            f=self.fingers[m]+motion[m-1]
            pts=np.c_[j+672+6.9*(f[:,0]+47.4375),base-5*(f[:,1]-24.48)]
            cv2.polylines(im,[np.rint(pts).astype('int32')],False,[blue,violet][m-1],3,aa)
        q=self.q[idx]
        order=sorted(np.argsort(q[:,0]),key=lambda i:2 if i==6 else int(i==5))
        for k,(base,x,y,s) in enumerate(self.views):
            view=base.copy()
            self.rotor(view,row[1],x,y,s)
            for m in (2,1):
                f=self.fingers[m]+motion[m-1]
                top=np.c_[x+s*f[:,0],y-s*f[:,1]]
                z=y-s*(4.2+motion[m-1,1])
                profile=np.rint([*(top.tolist()),[top[-1,0],z],[top[0,0],z]]).astype(np.int32)
                if m==2:cv2.fillPoly(view,[profile],light,aa)
                cv2.polylines(view,[profile],True,[blue,violet][m-1],2,aa)
                cv2.polylines(view,[profile[:-2]],False,[blue,violet][m-1],3,aa)
            outlines=[]
            for o in self.wings:
                v=np.asarray(o['vertices'])+[0,*motion[o['move']-1]]
                proj=np.c_[x+s*v[:,1],y-s*v[:,2]]
                if o==self.wings[0]:hull(view,proj,pale,None)
                outlines.append(proj)
            for i in order:
                if self.out[idx,i]:continue
                a=q[i]
                radius=p['diameter']*.5;h=p['length']*.5-radius
                u=np.array([a[1],-a[2]])*s+[x,y]
                v=np.array([a[4],-a[5]])*h*s
                cloud=np.vstack((C*radius*s+(u+v),C*radius*s+(u-v)))
                fc,ec=([gold,rust] if i==6 else [mint,green]if i==5 else [muted,gray])
                hull(view,cloud,fc,ec,2 if i in (6,5) else 1)
                if i in [6,5] and 16<u[0]<view.shape[1]-16 and 16<u[1]<view.shape[0]-16:
                    txt(view,*u,i,24 if k else 16,navy,True,'m')
            for a in outlines:hull(view,a,None,teal,2)
            if k:cv2.rectangle(view,(0,0),(363,431),muted,2)
            x0,y0=[(j+8,213),(j+487,216)][k]
            im[y0:y0+view.shape[0],x0:x0+view.shape[1]]=view
        angle=np.degrees(np.arcsin(np.clip(abs(q[6,5]),0,1)))
        txt(im,j+26,819,'Capsule 6 tilt',19,rust,True)
        txt(im,j+211,819,f'{angle:.0f}°' if not self.out[idx,6] else 'Out',25,rust,True,'r')
        txt(im,j+26,851,'from horizontal',17,gray)
        st='PULSE ON' if self.bursts[idx] else 'Shelf idle'
        if self.i and idx==len(self.data)-1:st='STALL   /   HOLD LAST FRAME'
        txt(im,j+848,140,st,20,sea if self.bursts[idx]else white,True,'r')
        for x,n in zip([123,306,475],[self.active[idx].sum(),self.pulse_n[idx],self.out[idx].sum()]):
            txt(im,j+x,911,n,35,navy,True,'m')
        for a,r in enumerate(rows[self.i]):
            x=j+637+28*a;t=row[0]
            fc=teal if r['drops'] else rust
            if t<r['end_s'] and idx!=len(self.data)-1:fc=gray if t>=r['start_s'] else muted
            fill(im,(x-11,895),(x+11,930),fc)
            txt(im,x,912,a+1,17,white if fc!=muted else navy,True,'m')
old,new=Side(0),Side(1)
assert rows[0][3]['seat']==6 and rows[1][3]['seat']==-1 and rows[1][3]['status']=='stall'
template=np.full((H,W,3),255,np.uint8)
fill(template,(0,0),(W,96),navy)
txt(template,30,32,'What changes when we reverse the teeth?',34,white,True)
txt(template,30,73,'Selected 16-capsule simulation   •   BJ1 23.31 × 8.35 mm   •   Seed 155621   •   8 teeth per row   •   Opposing rails at 18 Hz   •   No shaker',21,sea)
old.static(template);new.static(template)
def draw(k,speed):
    im=template.copy()
    for obj in [old,new]:obj.mobile(im,min(k,len(obj.data)-1))
    txt(im,W-38,33,f'{k/200:.3f} s',32,white,True,'r')
    txt(im,W-38,72,speed,19,sea,True,'r')
    if k<500:msg='Follow gold capsule 6. The two piles start in identical positions. Only the slopes of the teeth change.'
    elif k<1050:msg='Look at the blue and pink rows. The tooth faces in A slope down toward the drum. In B they slope up.'
    elif k<1470:msg='Three capsules get out ahead of 6 in each run. In B, the back of capsule 6 begins to lift.'
    elif k<1620:msg='Watch the fourth turn. The drum pocket is about to open beneath the gold capsule.'
    elif k<1760:msg='The capsule sits flat in A. In B, the gold capsule tips above 50° and the green capsule moves in behind it.'
    elif k<1794:msg='The drum begins to turn. In B, the pocket starts closing with no capsule fully seated.'
    elif k<1970:msg='The reversed drum stalls about 5° into closing. The original drum carries capsule 6 around.'
    else:msg='A finished all eight turns. B stopped on turn four. In 24 matched piles, A had 14 clean runs and B had 7.'
    fill(im,(23,958),(1777,963),pale);fill(im,(23,958),(23+1754*k/2030,963),teal)
    txt(im,30,998,msg,24,navy,True)
    txt(im,30,1047,'The gold and green markers follow the same two capsules in each run. Both views show the drum in section. Projected shapes can overlap.',20,gray)
    txt(im,30,1085,'The rails are separated vertically in the inset. The green turn markers show releases. The brown marker shows a stalled drum.',20,gray)
    txt(im,30,1118,'Both models use the same pulse rule and 45 mm shelf height. This clip ends after turn four. Physical testing is still needed.',19,gray)
    return im
def playback(k):
    return '4× slower' if 1430<=k<1850 else 'Real time'
if __name__=='__main__':
    tag=datetime.now().strftime('%y%m%d_%H%M')
    print(tag,flush=True)
    for k in [0,1420,1745,1794,2030]:
        im=draw(k,playback(k))
        Image.fromarray(im).resize((1080,682)).save(here/f'proofreverse{k}_{tag}.png')
        if k==1745:Image.fromarray(im).save(here/f'reversal_{tag}.png')
    if '--video' in sys.argv:
        dest=here/f'reversal_{tag}.mp4'
        cmd=['ffmpeg','-filter_threads','1','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','50','-i','-','-pix_fmt','yuv420p','-vcodec','libx264','-threads','3','-crf','17','-preset','veryfast','-movflags','+faststart',str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
            for k in [*range(0,1430,4),*range(1430,1850),*range(1850,2030,4),2030]:
                duration=75 if k in (0,1794) else 150 if k==2030 else 1
                arr=draw(k,'Paused' if duration>1 else playback(k))
                payload=arr.tobytes()
                for _ in range(duration):pipe.stdin.write(payload)
            pipe.stdin.close()
            if pipe.wait():raise RuntimeError('encoder failed')

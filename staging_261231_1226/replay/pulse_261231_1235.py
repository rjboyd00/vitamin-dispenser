"""Two views of the same marked capsules at each 5 ms trace sample. No interpolated poses."""
from screen_261231_1232 import *
from PIL import Image, ImageDraw, ImageFont
import subprocess, functools, shutil
from scipy.spatial import ConvexHull
from datetime import datetime
W=1680;H=1080;A=2
S=7;Y=871
ink='#0C3043';muted='#416379';faint='#E6EFF3';bg='#F4F8F9';teal='#006E67';mint='#64E1C6';blue='#1D5894';red='#B04624';gold='#FFBD45';edge='#743F08';gray='#ACC3D1'
T=np.load(home/'positions_261231_1232.npz')
p,fix,sense=next(matched())
n=len(p['q']);D=p['diameter'];h=(p['length']-D)/2
marks=[4,8,11,13]
@functools.lru_cache(None)
def font(size,strong):
    f=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if strong else 'Arial.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if strong else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(f),int(size*A))
def pt(x,y):return (int(round(A*x)),int(round(A*y)))
def box(x,y,u,v,color):d.rectangle((*pt(x,y),*pt(u,v)),fill=color)
def label(x,y,s,size=21,col=ink,strong=False,align='l'):
    d.text(pt(x,y),str(s),font=font(size,strong),fill=col,anchor=align+'m')
def poly(p,c,e=None,lw=1.4):
    a=[pt(x,y) for x,y in p]
    d.polygon(a,c)
    if e:d.line([*a,a[0]],e,width=round(A*lw),joint='curve')
def line(a,b,c,w=1):d.line((*pt(*a),*pt(*b)),c,width=round(A*w))
def dot(x,y,r,c):d.ellipse((*pt(x-r,y-r),*pt(x+r,y+r)),fill=c)
def Z(z):return Y-z*S
class Trial:
    def __init__(self,i,arm,raw):
        self.i=i; self.arm=arm
        self.left=25+824*i
        self.raw=raw
        self.parts=shape(arm,'H24')
        self.q=raw[:,2:-8].reshape((-1,n,6))
        self.active=(self.q[:,:,1]<-21.675)&(self.q[:,:,2]<44)
        self.seen=np.maximum.accumulate(self.active,axis=0)
        self.arrived=np.where(self.active.any(0),self.active.argmax(0)*.005,-1)
        self.pulse=np.linalg.norm(raw[:,-4:-2],axis=1)>1e-7
        self.starts=np.where(self.pulse&~np.r_[False,self.pulse[:-1]])[0]
        self.wings=[o for o in self.parts if o['role']=='vee_wing']
        self.teeth=[o for o in self.parts if o['role']=='capped_v' and o['move']==1]
        assert len(self.wings)==2 and len(self.teeth)==5
        if i:
            assert np.allclose(self.arrived[marks],[8.945,8.96,9.01,9.17])
            assert len(self.starts)==7
        else:assert np.all(self.arrived[marks]<0)
    def view(self,k,axis):
        front=axis==0
        j=self.left
        x=j+175 if front else j+641+S*26.5
        X=lambda a:x+S*a
        # Both views crop at the same supply region. Only centers upstream of the fixed ramp are drawn.
        x1,x2=(X(-16),X(16)) if front else (X(-73.2),X(-21.675))
        z0=Z(88)
        label((x1+x2)/2,217,'END VIEW' if front else 'SIDE VIEW    /    TO DRUM  →',19,muted,True,'m')
        q=self.q[k]; ry,rz,_,_,sy,sz,*_=self.raw[k,-8:]
        for o in self.parts:
            if o['id'] in ((68,94,51,52) if front else (54,48,49,65,66,67)):
                v=np.array(o['vertices'],float)
                if front:v[:,0]=np.clip(v[:,0],-20,20)
                a=np.c_[X(v[:,axis]),Z(v[:,2])]
                poly(a[ConvexHull(a).vertices],faint,gray,1.1)
        line((x1,Z(1)),(x2,Z(1)),gray,2)
        if front:
            # Project the upper envelope of both moving rail halves onto the transverse view.
            for o in (self.teeth[-1],next(u for u in self.parts if u['move']==2 and u['role']=='capped_v' and max(v[1] for v in u['vertices'])>-25)):
                v=np.asarray(o['vertices'])
                a=np.c_[X(v[:,0]),Z(v[:,2]+rz)]
                poly(a[ConvexHull(a).vertices],'#D5E7F6',blue,2)
        else:
            a=[]
            for o in self.teeth:
                v=np.asarray(o['vertices']);v=v[(abs(v[:,0])==1.4)&(v[:,2]>5)]
                a.extend(np.c_[X(v[:,1]+ry),Z(v[:,2]+rz)])
            poly([(a[0][0],Z(4.2+rz)),*a,(a[-1][0],Z(4.2+rz))],'#D5E7F6',blue,2)
        # Front shows the full V opening. Side shows the translucent extent of the two wings.
        for o in self.wings[:2 if front else 1]:
            v=np.asarray(o['vertices']); a=np.c_[X(v[:,axis]+(0 if front else sy)),Z(v[:,2]+sz)]
            a=a[ConvexHull(a).vertices];poly(a,('#008F82' if self.i else '#526E80') if front else '#D5EAE8',teal if self.i else ink,2)
        for idx in sorted(np.argsort(-q[:,1] if front else q[:,0]),key=lambda idx:int(idx in marks)):
            v=q[idx]
            if v[1]>=-21.675 or v[2]<0:continue
            # Round ends and segment radius give the orthographic projection of a spherocylinder.
            a=pt(X(v[axis]-h*v[axis+3]),Z(v[2]-h*v[5]));b=pt(X(v[axis]+h*v[axis+3]),Z(v[2]+h*v[5]))
            selected=idx in marks
            for radius,c in [(D*S/2,(116,63,8,188) if selected else (58,89,114,142)),(D*S/2-1.6,(255,187,60,210) if selected else (192,213,229,174))]:
                rr=round(radius*A)
                psi=np.arctan2(b[1]-a[1],b[0]-a[0])
                theta=np.linspace(psi-np.pi/2,psi+np.pi/2,30)
                delta=np.c_[np.cos(theta),np.sin(theta)]*rr
                d.polygon([tuple(row) for row in np.vstack((b+delta,a-delta)).round().astype(int)],c)
        # Locate the shelf edges over the capsule projections for legibility.
        for o in self.wings[:2 if front else 1]:
            v=np.asarray(o['vertices']);a=np.c_[X(v[:,axis]+(0 if front else sy)),Z(v[:,2]+sz)]
            a=a[ConvexHull(a).vertices]
            d.line([pt(*c) for c in [*a,a[0]]],teal if self.i else ink,width=A*2,joint='curve')
        line((x1-5,Z(44)),(x2+4,Z(44)),(28,94,140,120),.9)
        if not front:
            y=Z(44)
            for xa in range(int(x1),int(x2),12):line((xa,y),(xa+6,y),blue,1)
            label(j+770,y,'44',16,blue,True,'m')
            label((x1+x2)/2,Z(10),'18 Hz  •  Inclined stairs',17,blue,True,'m')
        else:
            box(x-91,Z(10)-15,x+91,Z(10)+15,bg)
            label(x,Z(10),'Shelf gap 13.5 mm',18,blue,True,'m')
    def draw(self,k):
        j=self.left;running=self.pulse[k];stair=int(self.active[k].sum())
        box(j,117,j+803,893,bg)
        box(j,117,j+803,186,teal if self.i else '#37576D')
        label(j+20,151,'B    Pulsed V shelf' if self.i else 'A    Fixed V shelf',31,'white',True)
        label(j+777,151,f'{stair} on stairs',30,'white',True,'r')
        line((j+350,206),(j+350,866),'#C7D9E1')
        self.view(k,0);self.view(k,1)
        for idx in (0,1):
            left=j+62+idx*339
            cx=left+112 if not idx else j+577
            if not idx:
                label(cx,266,'Fixed' if not self.i else ('PULSE 6' if running else 'Clutch open'),22,(teal if self.i else muted),True,'m')
            else:
                # True offsets of the shelf, displayed as a 21 pixels/mm Y-Z path.
                if self.i:
                    center=j+527
                    label(j+390,262,'Travel',18,muted,True)
                    line((center-50,265),(center+50,265),gray,.9)
                    line((center,246),(center,284),gray,.9)
                    v=self.raw[max(k-23,0):k+1,-4:-2]
                    d.line([pt(center+y*21,265-z*21) for y,z in v],teal,width=A*2)
                    dot(center+v[-1,0]*21,265-v[-1,1]*21,5,teal)
                    label(j+761,263,'2 orbits per pulse',18,teal,True,'r')
                else:label(cx,264,'Stationary shelf',19,muted,True,'m')
        label(j+19,923,'New on stairs',22,ink,True)
        arrivals=int((self.seen[k,marks]&~self.seen[1750,marks]).sum())
        for idx in range(4):
            dot(j+184+idx*31,923,11,gold if idx<arrivals else '#DAE6EC')
        label(j+780,924,['4 exits in 8 turns','8 exits in 8 turns'][self.i]+'   •   full run',21,ink,True,'r')
left=Trial(0,FIX,T['fixed']);right=Trial(1,SENSE,T['coupled'])
def frame(k):
    global d
    f=Image.new('RGB',(W*A,H*A),'white');d=ImageDraw.Draw(f,'RGBA')
    box(0,0,W,99,ink)
    label(33,34,'Can the staircase drive release a stalled queue?',35,'white',True)
    label(33,74,'One simulated fill  •  16 capsules  •  same starting poses  •  no bottle shaker  •  24× slow motion',22,mint)
    label(W-32,34,f'{k/200:.3f} s',34,'white',True,'r')
    label(W-32,74,'SIMULATION TIME',17,mint,True,'r')
    left.draw(k);right.draw(k)
    y=951;box(26,y,W-25,y+5,faint);box(26,y,26+(W-51)*(k-1750)/100,y+5,teal)
    if k<1769:msg='Gold marks the same four capsules in both runs. The stairs under the fixed shelf are already empty.'
    elif k<=1790:msg='Two capsules remain on the stairs. The ideal clutch briefly connects shelf B to the stair drive.'
    elif k<1834:msg='Several capsules enter the stair zone after the pulse. The fixed shelf is still holding its queue.'
    else:msg='Four capsules refill the stairs under shelf B. The pulse released a group, leaving the drum to meter single capsules.'
    label(33,988,msg,25,ink,True)
    label(33,1029,'Count uses centers below the 44 mm line, upstream of the ramp. Projections can overlap. The side outline marks the shelf wings.',19,muted)
    label(33,1058,'Ideal count sensor and clutch  •  30 mm neck  •  BI1 23.06 × 8.34 mm  •  seed 155501  •  physical validation pending',19,muted)
    return f.resize((W,H),Image.Resampling.LANCZOS)
def movie(dest):
    cmd=['ffmpeg','-loglevel','error','-n','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25/3','-i','-','-vf','fps=25','-pix_fmt','yuv420p','-vcodec','libx264','-threads','2','-crf','17','-preset','veryfast','-movflags','+faststart',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for i in range(1750,1851):
            a=frame(i).tobytes()
            p.stdin.write(a*(16 if i in [1750,1850] else 1))
        p.stdin.close()
        if p.wait():raise RuntimeError('encoding failure')
if __name__=='__main__':
    tag=datetime.now().strftime('%y%m%d_%H%M')
    for i in [1750,1781,1850]:
        f=frame(i);f.resize((1080,694)).save(home/f'proof{i}_{tag}.png')
        if i==1781:f.save(home/f'refill_{tag}.png')
    print(tag,flush=True)
    if '--video' in sys.argv:movie(home/f'refill_{tag}.mp4')

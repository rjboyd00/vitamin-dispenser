"""Side cutaways rendered from body-local collision meshes and the recorded 3D pose at each sample."""
import sys,ctypes as ct,json,gzip,subprocess,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw,ImageFont,ImageColor
D=Path(__file__).resolve().parent
lib=ct.CDLL(str(D/'facets_270101_1316.dylib'))
lib.paint.argtypes=[ct.c_int]*3+[ct.c_void_p]*2
lib.paint.restype=None
W,H=1728,972
w,h=806,518
scale=2
navy='#113149';mu='#4b6676';paper='#f8faf8';green='#00766f';red='#ac254f'
@lru_cache(None)
def font(px,bold):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',px)
def txt(x,y,t,px,c=navy,b=True,anchor='lm'):
    d.text((x,y),t,fill=c,font=font(px,b),anchor=anchor)
def prep(g,right):
    j=g['j'];b=g['b'];v=np.array(g['xyz']);idx=j-(3 if right and j>100 else 0)
    if b==0:
        if j==23:return
        if j==21:v[:,0]=np.clip(v[:,0],-8.,2.5)
        c='#90acbe'if j in (21,22)else '#528399'
    elif b in [2,3]:
        if v[:,1].max()<-47:return
        c='#38ab9d' if b==2 else '#6bbebc'
    elif b==4:
        if idx in [148,149,150,151]:return
        c='#367e8e' if idx in [152,153] else '#648399'
    elif b in [5,6]:
        # Section planes through the jaws remove material far from the tablet.
        v[:,0]=np.clip(v[:,0],-10.5,7.4)
        c='#9e83cc'
    elif b==7 and right:c='#ec4071'
    else:c='#ffbe3e' if g['name']=='geom1' else '#4c9fff'
    m=ConvexHull(v)
    return (b,j,v,m.simplices,m.equations[:,:3],np.array(ImageColor.getrgb(c)))
runs=json.load(gzip.open(D/'poses_270101_1315.json.gz','rt'))
class Card:
    def __init__(self,r,side):
        self.a=np.array(r['poses'])
        self.R=Rotation.from_quat(self.a[:,:,[4,5,6,3]].reshape(-1,4)).as_matrix().reshape(*self.a.shape[:2],3,3)
        self.geo=[g for o in r['parts']if (g:=prep(o,side))]
        self.side=side
        self.r=r
    def render(self,k):
        i=min(k,len(self.a)-1)
        if self.side and i==103 and hasattr(self,'held'):return self.held
        zoom=np.clip((i-132)/38,0,1)
        zoom=.5-.5*math.cos(zoom*math.pi)
        z=25.3-zoom*24.5
        y=-13.6+zoom*11
        mag=15.85-zoom*9.80
        az=-.23-.44*zoom;el=.28-.13*zoom
        C,S,E,F=math.cos(az),math.sin(az),math.cos(el),math.sin(el)
        eye=np.array([[-S,C,0],[C*F,S*F,-E],[C*E,S*E,F]])
        def project(v):
            uv=(v-[0,y,z])@eye.T
            uv[:,:2]=((uv[:,:2]*mag)+[w/2,h/2])*scale
            return uv
        parts=[]
        for b,j,v,faces,norm,col in self.geo:
            xyz=project(v@self.R[i,b].T+self.a[i,b,:3])
            n=norm@self.R[i,b].T@eye.T
            sel=n[:,2]>.0001
            colors=np.clip(col*(.66+.44*np.maximum(0,n[sel]@[-.29,-.73,.62])[:,None])+.28*np.maximum(0,n[sel]@[-.17,-.35,.92])[:,None]**14*100,0,255)
            parts.append(np.column_stack([xyz[faces[sel]].reshape(-1,9),colors,np.full(len(colors),j)]))
        arr=np.ascontiguousarray(np.vstack(parts),np.float32)
        bg=np.empty((h*scale,w*scale,3),np.uint8);bg[:]=[228,237,241]
        lib.paint(w*scale,h*scale,len(arr),arr.ctypes.data,bg.ctypes.data)
        im=Image.fromarray(bg).resize((w,h),Image.Resampling.LANCZOS)
        out=(im,lambda point:project(np.array([point]))[0,:2]/scale)
        if self.side and i==103:self.held=out
        return out

cards=[Card(r,j)for j,r in enumerate(runs)]
def frame(k):
    global d
    im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
    txt(42,36,'THROAT STUDY    /    TWO OVAL TABLETS    /    11.9 × 6.4 × 4.3 mm',19,green)
    txt(42,92,'What stops the holdback finger?',45)
    for j,(c,label,sub) in enumerate(zip(['#e8900a','#2579d2','#c12357'],['First tablet','Second tablet','Finger'],[1115,1310,1545])):
        d.ellipse((sub,76,sub+18,94),fill=c);txt(sub+28,86,label,21)
    for j,card in enumerate(cards):
        x=42+j*838;top=193
        txt(x,153,'A    Timed jaws'if not j else 'B    Timed jaws + finger',28)
        frozen=j and k>103
        txt(x+w,153,('Held at 1.03 s' if frozen else f'{k/100:.2f} s'),23,red if frozen else mu,True,'rm')
        pic,point=card.render(k)
        im.paste(pic,(x,top))
        if j and k>=86:
            px,py=point(next(c[2]for c in reversed(card.r['contacts'])if c[0]<=k))
            px+=x;py+=top
            d.ellipse((px-18,py-18,px+18,py+18),outline='white',width=4)
            d.ellipse((px-22,py-22,px+22,py+22),outline=red,width=3)
            d.line([px-17,py-16,px-73,py-70,x+136,py-70],red,3)
            d.rounded_rectangle((x+22,py-91,x+165,py-49),radius=7,fill=red)
            txt(x+94,py-70,'Contact',22,'white',True,'mm')
        if not j and k>=170:
            a,b=point([0,0,-32])
            for s in range(x+28,x+w-26,18):d.line([s,top+b,s+9,top+b],navy,2)
            txt(x+25,top+b-18,'Exit plane',18)
        sec='Moving uphill' if k<71 else 'Approaching the jaws' if k<79 else 'Tablet detected'
        if j:
            if k>=79:sec='Finger descending'
            if k>=86:sec='Second tablet blocks the tip'
            if k>=98:sec='Turn withheld   /   0 exits'
            info='Closure requires three readings below 0.32 mm.' if k<98 else 'At the check, the finger is 4.75 mm short of closed.'
        else:
            if k>=98:sec='Jaws opening'
            if k>=108:sec='First tablet in the pocket'
            if k>=133:sec='Drum turning'
            if k>=205:sec='One exit at 2.041 s'
            info='Jaw opening scheduled at 0.98 s.' if k<98 else 'The first tablet drops between the jaws.'if k<133 else 'The 15.6° seating angle exceeds the 3° limit.'
        txt(x,747,sec,26,red if j and k>=86 else green)
        txt(x,783,info,20,mu,False)
    d.rectangle((0,817,W,H),fill=navy)
    notes=[(0,'Both simulations start with the same two tablets. The second tablet approaches faster on the right.'),
           (79,'At 0.79 s both controllers register a tablet. On the right, the pink finger starts to descend.'),
           (86,'The second tablet reaches the tip while the first is still resting on the purple jaws.'),
           (98,'The timed jaws open. The finger cannot close, so the controller on the right keeps the jaws shut.'),
           (133,'The left drum turns with a skewed tablet. The right replay has ended and remains paused.'),
           (205,'One tablet exits on the left, but neither run meets the full acceptance criteria.')]
    txt(43,863,next(t for a,t in reversed(notes)if k>=a),25,'white')
    txt(43,920,'MuJoCo simulation    /    Case 7128    /    10 ms frames    /    Partial cutaway of ramp, jaws, and drum    /    Matched starts with different trajectories',19,'#c5dbe4',False)
    return im
if __name__=='__main__':
    if 'preview'in sys.argv:
        for k in [79,112,205]:frame(k).resize((1120,630)).save(D/f'check_{k}_270101_1317.png')
    else:
        frame(112).save(D/'throat_270101_1317.png')
        pr=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'throat_270101_1317.mp4')],stdin=subprocess.PIPE)
        for k in range(57,211):
            b=frame(k).tobytes()
            for _ in range({64:13,79:20,87:24,98:30,112:30,133:18,180:12,205:36}.get(k,1)):pr.stdin.write(b)
        pr.stdin.close()
        assert pr.wait()==0

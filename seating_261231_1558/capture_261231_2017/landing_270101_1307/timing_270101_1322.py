"""Side cutaways rendered from body-local collision meshes and the recorded 3D pose at each sample."""
import sys,ctypes as ct,json,gzip,subprocess,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw,ImageFont,ImageColor
D=Path(__file__).resolve().parent
lib=ct.CDLL(str(D.parent/'blade_replay_270101_1314'/'facets_270101_1316.dylib'))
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
    j=g['j'];b=g['b'];v=np.array(g['xyz']);idx=j
    if b==0:
        if j==23:return
        if j==21:v[:,0]=np.clip(v[:,0],-8.,2.5)
        c='#90acbe'if j in (21,22)else '#528399'
    elif b in [2,3]:
        if v[:,1].max()<-47:return
        c='#38ab9d' if b==2 else '#6bbebc'
    elif b==4:
        if idx in [146,147,148,149]:return
        c='#367e8e' if idx in [150,151] else '#648399'
    elif b in [5,6]:
        # Section planes through the jaws remove material far from the tablet.
        v[:,0]=np.clip(v[:,0],-10.5,7.4)
        c='#9e83cc'
    elif b==7:c='#ffbe3e'
    else:c='#ffbe3e' if g['name']=='geom1' else '#4c9fff'
    m=ConvexHull(v)
    return (b,j,v,m.simplices,m.equations[:,:3],np.array(ImageColor.getrgb(c)))
runs=json.load(gzip.open(D/'frames_270101_1321.json.gz','rt'))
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
        zoom=np.clip((i-int(self.r['meta']['turn']))/42,0,1)
        zoom=.5-.5*math.cos(zoom*math.pi)
        z=21.8-zoom*21.0
        y=-6.7+zoom*4.1
        mag=24.65-zoom*18.6
        az=-.09-.58*zoom;el=.14+.01*zoom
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
def frame(k,compare=False):
    global d
    im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
    txt(42,36,'DRUM TIMING    /    ONE CAPLET    /    12.69 × 6.74 × 4.49 mm',19,green)
    txt(42,92,'What changes in 140 milliseconds?',44)
    txt(W-45,93,'Each view at its own turn check' if compare else 'Matched simulation clocks',23,mu,True,'rm')
    for j,card in enumerate(cards):
        x=42+j*838;top=193
        meta=card.r['meta'];tick=int(meta['turn']);exit_t=float(meta['lower_s'])
        now=tick if compare else k
        txt(x,153,'A    Original control' if not j else 'B    Calibrate, wait, and recheck',28)
        txt(x+w,153,f'{now/100:.2f} s',23,mu,True,'rm')
        pic,point=card.render(now)
        im.paste(pic,(x,top))
        if now>=tick+46:
            a,b=point([0,0,-32])
            for s in range(x+28,x+w-26,18):d.line([s,top+b,s+9,top+b],navy,2)
            txt(x+25,top+b-18,'Exit plane',18)
        if now>=tick:
            deg=float(meta['angle'])
            sec=f'{deg:.1f}° at turn check     /     '+('Pass' if j else 'Outside the 3° limit')
            hint='One exit at %.3f s'%exit_t if now>=exit_t*100 else 'Maximum angle across the last three readings.'
            color=green if j else red
        else:
            sec='Settling on the shelf' if now>=110 else 'Feeding the pocket'
            hint='The revised control is waiting to check again.' if now>=110 else 'The launch and initial motion are identical.'
            color=navy
        txt(x,747,sec,26,color)
        txt(x,783,hint,21,mu,False)
    d.rectangle((0,817,W,H),fill=navy)
    note='The caplet is still rocking when the original drum starts.' if k>=110 else 'The two controllers see the same caplet approaching the rotating shelf.'
    if k>=124:note='Only the revised controller meets the seating rule. Both trials produce one exit.'
    if compare:note='The angle score includes the preceding 20 ms. The two views here are 140 ms apart.'
    txt(43,863,note,25,'white')
    txt(43,920,'MuJoCo    /    Case 7084    /    Recorded every 10 ms    /    Partial cutaway    /    Angle measured from simulation poses    /    One example',19,'#c5dbe4',False)
    return im
if __name__=='__main__':
    if 'test'in sys.argv:frame(124,True).resize((1024,576)).save(D/'preview_270101_1322.png')
    else:
        frame(124,True).save(D/'timing_270101_1322.png')
        pr=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'timing_270101_1322.mp4')],stdin=subprocess.PIPE)
        for k in range(52,205):
            buf=frame(k).tobytes()
            for _ in range({69:22,110:26,124:18,163:12,198:36}.get(k,2 if 95<=k<=125 else 1)):pr.stdin.write(buf)
            if k==124:
                still=frame(124,True).tobytes()
                for _ in range(62):pr.stdin.write(still)
        pr.stdin.close()
        assert pr.wait()==0

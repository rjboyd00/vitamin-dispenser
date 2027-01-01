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
w,h=806,480
scale=2
navy='#113149';mu='#4b6676';paper='#f8faf8';green='#00766f';red='#ac254f'
@lru_cache(None)
def font(px,bold):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',px)
def txt(x,y,t,px,c=navy,b=True,anchor='lm'):
    d.text((x,y),t,fill=c,font=font(px,b),anchor=anchor)
import zipfile,io
from stages_270101_1333 import angles

class Front:
    def __init__(self,seed,start,color):
        self.start=start
        with zipfile.ZipFile(D/'rolls_270101_1329.zip')as f,np.load(io.BytesIO(f.read(seed+'.npz')))as v:
            assert np.allclose(v['q'][:,5],v['q'][:,6])
            self.z=v['motion'][v['ticks']%16==0]
            assert np.array_equal(self.z[::10,:7],v['q'][:len(self.z[::10]),-7:])
        self.tilt,self.pitch,self.yaw=angles(self.z)
        self.geo=[]
        for part in json.loads((D/'parts_270101_1404.json').read_text()):
            b,j=part['b'],part['j']
            if j in [145,149,154]:continue
            v=np.array(part['xyz'])
            hull=ConvexHull(v)
            col=color if b==7 else '#9777cf' if b in (5,6)else '#279d9a'if 150<=j<=153 else '#8096a6'
            self.geo.append((b,j,v,hull.simplices,hull.equations[:,:3],np.array(ImageColor.getrgb(col))))
    def render(self,k):
        i=min(self.start+k,len(self.z)-1)
        q=self.z[i]
        orientation={4:Rotation.from_rotvec([0,q[7],0]).as_matrix(),5:np.eye(3),6:np.eye(3),7:Rotation.from_quat(q[[4,5,6,3]]).as_matrix()}
        position={4:np.zeros(3),5:np.array([q[8],0,0]),6:np.array([-q[8],0,0]),7:q[:3]}
        z=22.35;y=-4.5;mag=23

        az=-1.43;el=.15
        C,S,E,F=math.cos(az),math.sin(az),math.cos(el),math.sin(el)
        eye=np.array([[-S,C,0],[C*F,S*F,-E],[C*E,S*E,F]])
        def project(v):
            uv=(v-[0,y,z])@eye.T
            uv[:,:2]=((uv[:,:2]*mag)+[w/2,h/2])*scale
            return uv
        parts=[]
        for b,j,v,faces,norm,col in self.geo:
            xyz=project(v@orientation[b].T+position[b])
            n=norm@orientation[b].T@eye.T
            sel=n[:,2]>.0001
            colors=np.clip(col*(.66+.44*np.maximum(0,n[sel]@[-.29,-.73,.62])[:,None])+.28*np.maximum(0,n[sel]@[-.17,-.35,.92])[:,None]**14*100,0,255)
            parts.append(np.column_stack([xyz[faces[sel]].reshape(-1,9),colors,np.full(len(colors),j)]))
        arr=np.ascontiguousarray(np.vstack(parts),np.float32)
        bg=np.empty((h*scale,w*scale,3),np.uint8);bg[:]=[228,237,241]
        lib.paint(w*scale,h*scale,len(arr),arr.ctypes.data,bg.ctypes.data)
        im=Image.fromarray(bg).resize((w,h),Image.Resampling.LANCZOS)
        return im,i
views=[Front('153051552',998,'#ffba35'),Front('153051553',1028,'#3896ee')]

def frame(k):
    global d
    im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
    txt(40,38,'CROSS SECTION    /    OVAL TABLET    /    11.5 × 5.6 × 4.0 mm    /    ONE TABLET IN EACH RUN',19,green)
    txt(40,91,'A flat approach can end on edge',46)
    txt(W-43,48,'CENTER AT RIM HEIGHT',18,mu,True,'rm')
    txt(W-43,89,f'{k:+d} ms' if k else '0 ms',37,navy,True,'rm')
    for j,c in enumerate(views):
        x=42+838*j
        pic,i=c.render(k)
        txt(x,152,'A    Edge-on landing'if j==0 else 'B    Near-flat landing',28)
        txt(x+w,152,f'{i/1000:.3f} s',22,mu,True,'rm')
        im.paste(pic,(x,183))
        # Face tilt curve. Shaded time marker follows the real measured angle.
        col=['#bf7511','#1165ae'][j]
        txt(x,705,f'Face tilt   {c.tilt[i]:.1f}°',27,col)
        txt(x,750,f'Pitch   {c.pitch[i]:.1f}°     Yaw   {c.yaw[i]:.1f}°',19,mu,False)
        left=x+285;right=x+w-8
        px=lambda a:left+(right-left)*(a+52)/252
        py=lambda a:768-a*.86
        for a in [0,45,90]:
            d.line((left,py(a),right,py(a)),'#bbcbd1',1)
            txt(left-7,py(a),str(a)+'°',14,mu,False,'rm')
        d.line((px(0),685,px(0),772),'#95abab',2)
        pt=[(px(a),py(c.tilt[c.start+a])) for a in range(-52,k+1)]
        if len(pt)>1:d.line(pt,col,4,joint='curve')
        a,b=pt[-1];d.ellipse((a-7,b-7,a+7,b+7),fill=col,outline='white',width=2)
    d.rectangle((0,800,W,H),fill=navy)
    notes=[(-52,'The orange tablet lies flat above a moving pocket. The blue tablet approaches later in the drum cycle.'),
         (-17,'The right jaw moves inward as the pocket rotates into place under the orange tablet.'),
         (0,'At zero, each tablet center passes rim height. Watch the tilt change as the tablets drop.'),
         (27,'Orange rolls onto its edge. Blue rocks toward its broad face.'),
         (106,'Both tablets exit later. Orange fails the tilt check and blue misses the 3° alignment limit in yaw.')]
    txt(42,848,next(t for a,t in reversed(notes)if k>=a),24,'white')
    txt(42,891,'Purple jaws    /    Teal insert    /    Gray drum    /    Housing, end plates, and feed path hidden',20,'#d2e8ea',False)
    txt(42,936,'MuJoCo    /    Case 537    /    Two different starts aligned at the first 1 ms sample below 22 mm    /    62.5 µs solver step',19,'#c5dbe4',False)
    return im
if __name__=='__main__':
    frame(130).save(D/'landing_270101_1429.png')
    for k in [-17,80,158]:frame(k).resize((1088,612)).save(D/f'sample_{k+52}_270101_1429.png')
    pr=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'landing_270101_1429.mp4')],stdin=subprocess.PIPE)
    for k in range(-52,201):
        b=frame(k).tobytes()
        for _ in range({-50:17,-10:16,0:23,40:16,200:36}.get(k,1)):pr.stdin.write(b)
    pr.stdin.close()
    assert pr.wait()==0

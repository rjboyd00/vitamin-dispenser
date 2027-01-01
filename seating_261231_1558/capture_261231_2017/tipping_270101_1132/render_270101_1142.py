from pathlib import Path
import numpy as np, json, ctypes as ct
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.spatial.transform import Rotation
root=Path(__file__).resolve().parent
paint=ct.CDLL(str(root/'surface_270101_1140.dylib')).paint
paint.argtypes=[ct.c_int]*3+[ct.c_void_p]*2+[ct.c_float,ct.c_int];paint.restype=None
runs=json.loads((root/'complete_270101_1141.json').read_text())['runs']
def style(g):
    n=g['name']; b=g['b']
    if b==0:
        if n.startswith(('part','cover','back_')) or n in ('v_82','ramp_6'):return
        if n.startswith(('prong','finger')):return '3f647b'
        return '98b0c0'
    if n=='visor12':return 'd74168'
    if b==4:
        if n=='roof' or ('guide' in n and '-' not in n):return
        return 'b7cbd7' if n=='track' else '7d9bad'
    if b in (1,9):return
    return {1:'96b6c4',2:'1facac',3:'ff8050',5:'6258a6',6:'955892',7:'187e87',8:'647b92',10:'557486',11:'d74168'}.get(b,'ffc244')
def rgb(code):return list(bytes.fromhex(code))
class View:
 def __init__(self,run=0,az=20,el=34,center=(0,-9,21),span=160):
    self.run=runs[run] if isinstance(run,int) else run;self.c=np.array(center);self.span=span
    a,e=np.radians([az,el]);x,y,z=np.cos(a),np.sin(a),np.sin(e)
    self.mat=np.array([[-y,x,0],[x*z,y*z,-np.cos(e)],[x*np.cos(e),y*np.cos(e),z]])
    self.shapes=[]
    for g in self.run['geoms']:
        color=style(g)
        if not color:continue
        self.shapes.append((g['b'],np.array(g['v']),np.array(g['f']),np.array(rgb(color))))
 def screen(self,v,w,h):return ((v-self.c)@self.mat.T)*(w/self.span)+np.array([w/2,h/2,0])
 def frame(self,ms,w,h,ratio=2,quality=12):
    w*=ratio;h*=ratio
    f=self.run['frames'][min(round(ms/5),len(self.run['frames'])-1)]
    p=np.array(f[1]);m=Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix()
    batches=[];colors=[]
    for b,v,faces,color in self.shapes:
        a=v@m[b].T+p[b,:3]
        batches.append(a[faces]);colors.extend([color]*len(faces))
    tris=np.concatenate(batches)
    norm=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1.e-9)
    norm[(norm@self.mat[2])<0]*=-1
    light=np.array([.28,-.43,.857]);half=light+self.mat[2];half/=np.linalg.norm(half)
    brightness=.56+.17*norm[:,2]+.36*np.maximum(norm@light,0)
    spec=np.maximum(norm@half,0)**26
    cl=np.array(colors)*brightness[:,None]+spec[:,None]*39
    geom=self.screen(tris,w,h)
    data=np.ascontiguousarray(np.column_stack((geom.reshape(-1,9),cl)),float)
    canvas=np.zeros((h,w,4),np.uint8)
    paint(w,h,len(geom),data.ctypes.data,canvas.ctypes.data,w/self.span,quality)
    return Image.fromarray(canvas).resize((w//ratio,h//ratio),Image.Resampling.LANCZOS)
def composite(bg,img,x,y,blur=10):
    if blur:
        shade=img.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda i:i*.19)
        bg.paste('#16435b',(x+3,y+int(1.45*blur),x+3+img.width,y+int(1.45*blur)+img.height),shade)
    bg.paste(img,(x,y),img)
if __name__=='__main__':
 bg=Image.new("RGB",(1080,630),'#edf3f4');v=View();im=v.frame(1350,1080,630,2,24);composite(bg,im,0,0);bg.save(root/'cutaway_270101_1142.png')


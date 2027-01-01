"""Orthographic cutaways of stored MuJoCo geometry, one depth-buffered frame per sample."""
import sys,ctypes as ct,json,subprocess,math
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
w,h=806,464
navy='#133046';mu='#506e7f';paper='#f7faf9';green='#006d63';red='#b33545'
colA='#398dea';colB='#ffb72e';purple='#9663c4'
@lru_cache(None)
def font(px,bold):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',px)
def ease(f):return .5-.5*math.cos(math.pi*max(0,min(1,f)))
class Run:
    def __init__(self,i):
        self.i=i
        a=np.load(D/f'trace_{i}_270101_1504.npz')
        self.rec=json.loads(str(a['rec']))
        self.meta=json.loads(str(a['meta']))
        self.q=a['q']
        self.pose=a['pose']
        self.signals=a['signals']
        self.turn=int(self.meta['turn'])*10
        self.ids=[0,3] if i==8178 else [4,2]
        self.intervals=[]
        self.center=[]
        for u in self.ids:
            self.intervals.append([self.rec[str(u)]['gate'],self.rec[str(u)]['off']])
            self.center.append(float(self.meta['lower_s'].split('|')[self.meta['lower_ids'].split('|').index(str(u))])*1000)
        j,k=sorted(self.intervals)
        self.pulses=[j,k]if j[1]<k[0]else [[j[0],k[1]]]
        self.geo=[]
        for part in json.loads(str(a['parts'])):
            b,j=part['b'],part['j']
            if j in [145,149,154]:continue
            if b>=7 and b-7 not in self.ids:continue
            v=np.array(part['xyz'])
            if b<4 and v[:,1].max()<-48:continue
            if b==0 and j in (23,110):continue
            if b in [5,6]:
                v[:,0]=np.clip(v[:,0],-13.,13.)
            hull=ConvexHull(v)
            col=colA if b==self.ids[0]+7 else colB if b==self.ids[1]+7 else purple if b in (5,6)else '#3ca9a0'if 150<=j<=153 else '#4e9f95'if b in (2,3)else '#91aab7'if b==0 else '#8aa4b5'
            self.geo.append((b,j,v,hull.simplices,hull.equations[:,:3],np.array(ImageColor.getrgb(col))))
    def render(self,tm,mode,p):
        k=round(tm*4)
        assert k/4==tm
        pose=self.pose[k]
        R=Rotation.from_quat(pose[:,[4,5,6,3]]).as_matrix()
        # Side view, end view, turn, outlet. Keep all body poses unchanged.
        if mode==1:
            az,el=-.12,.12
            z=26.;y=-13.9;mag=15.3;cx=0
        else:
            az,el=-math.pi/2,0.
            z=21.5;y=-4;mag=25.2;cx=0
            if mode==3:
                v=ease(p/.22)
                z=z*(1-v)+v*1.;mag=25.2*(1-v)+8.7*v
                u=ease((p-.77)/.23)
                z=z*(1-u)-u*30.;mag=mag*(1-u)+15.6*u
            if mode==4:z=-30.;mag=15.6
        C,S,E,F=math.cos(az),math.sin(az),math.cos(el),math.sin(el)
        eye=np.array([[-S,C,0],[C*F,S*F,-E],[C*E,S*E,F]])
        scale=2
        def project(v):
            uv=(v-[cx,y,z])@eye.T
            uv[:,:2]=((uv[:,:2]*mag)+[w/2,h/2])*scale
            return uv
        parts=[]
        for b,j,v,faces,norm,col in self.geo:
            if mode==1:
                if j in (146,147,148,153,156):continue
            elif b<4:continue
            xyz=project(v@R[b].T+pose[b,:3])
            if xyz[:,0].min()>w*scale or xyz[:,1].min()>h*scale or xyz[:,0].max()<0 or xyz[:,1].max()<0:continue
            n=norm@R[b].T@eye.T
            sel=n[:,2]>.0001
            colors=np.clip(col*(.66+.46*np.maximum(0,n[sel]@[-.29,-.73,.62])[:,None])+.25*np.maximum(0,n[sel]@[-.17,-.35,.92])[:,None]**18*100,0,255)
            parts.append(np.column_stack([xyz[faces[sel]].reshape(-1,9),colors,np.full(len(colors),j)]))
        arr=np.ascontiguousarray(np.vstack(parts),np.float32)
        bg=np.empty((h*scale,w*scale,3),np.uint8);bg[:]=[228,237,241]
        lib.paint(w*scale,h*scale,len(arr),arr.ctypes.data,bg.ctypes.data)
        im=Image.fromarray(bg).resize((w,h),Image.Resampling.LANCZOS)
        return im,lambda pt:project(np.array([pt]))[0,:2]/scale
runs=[Run(i)for i in [8178,1984]]

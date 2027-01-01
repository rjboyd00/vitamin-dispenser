"""Render the eight saved drums in a headless orthographic software rasterizer."""
import cadquery as cq
from numba import njit
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
from datetime import datetime
from pathlib import Path
import sys

@njit
def paint(points,triangles,lights,rgb,Z,ids,k,colors):
    for n,tri in enumerate(triangles):
        a,b,c=points[tri[0]],points[tri[1]],points[tri[2]]
        det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(det)<1e-8:continue
        for y in range(max(0,int(min(a[1],b[1],c[1]))),min(len(Z),int(max(a[1],b[1],c[1]))+1)):
            for x in range(max(0,int(min(a[0],b[0],c[0]))),min(Z.shape[1],int(max(a[0],b[0],c[0]))+1)):
                p=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/det
                q=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/det
                if p<0 or q<0 or p+q>1:continue
                d=p*a[2]+q*b[2]+(1-p-q)*c[2]
                if d>Z[y,x]:
                    Z[y,x]=d
                    ids[y,x]=k
                    for j in range(3):
                        colors[y,x,j]=min(255,rgb[j]*lights[n])
def unit(v):return np.array(v)/np.linalg.norm(v)
def rgb(s):return np.array(list(bytes.fromhex(s)))
from numba import set_num_threads
import csv
set_num_threads(1)
S=2
W,H=1800,1230
navy='#133447'
slate='#3E5F70'
teal='#007268'
blue='#24658E'
pale='#F4F8F8'
root=Path(__file__).resolve().parent
path=Path(sys.argv[1]) if len(sys.argv)>1 else sorted(root.glob('drum_set_*/eight_drums_*.step'))[-1]
stamp=datetime.now().strftime('%y%m%d_%H%M')
asm=cq.Assembly.load(str(path))
parts={name.split('/')[-1]:s.moved(loc) for s,name,loc,col in asm}
data=list(csv.DictReader(next(path.parent.glob('dimensions*.csv')).open()))
assert len(parts)==len(data)==8
cam=unit([.64,-1,1.55])
hor=unit([1,.64,0])
up=np.cross(cam,hor)
R=np.stack([hor,-up,cam])
im=Image.new('RGB',(W*S,H*S),pale)
draw=ImageDraw.Draw(im)
def rect(a,b,c,d,col):draw.rectangle((a*S,b*S,c*S,d*S),fill=col)
def txt(x,y,s,size=22,bold=False,col=navy,anchor='lt',limit=None):
    f=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    face=ImageFont.truetype(str(f),size*S)
    if limit:assert face.getlength(s)/S<limit,(s,face.getlength(s)/S,limit)
    draw.text((x*S,y*S),s,font=face,fill=col,anchor=anchor)

def draw_drum(key,x,y,axial):
    w,h=338*S,302*S
    v,f=parts[key].tessellate(.015,.045)
    verts=np.asarray([p.toTuple() for p in v])
    faces=np.asarray(f)
    a,b,c=verts[faces].transpose(1,0,2)
    normals=np.cross(b-a,c-a)
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
    # Extra occlusion on the floor and internal walls makes the blind pocket readable.
    box=parts[key].BoundingBox()
    mid=np.asarray(box.center.toTuple())
    local=(a+b+c)/3-mid
    inner=(np.hypot(local[:,0],local[:,2])<21.93) & (abs(local[:,1])<14.79)
    light=.51+.51*np.maximum(0,normals@unit([-.5,-.42,1]))+.23*np.maximum(0,normals@unit([1,.22,.3]))
    light[inner]*=np.clip(.28+np.maximum(0,local[inner,2]-.25)*.016,.28,.59)
    p=verts@R.T
    center=(p.max(0)+p.min(0))*.5
    v=(p-center)*5.1*S+[w/2,h/2-4*S,0]
    Z=np.full((h,w),-1e8,dtype=np.float32)
    ids=np.zeros_like(Z,dtype=np.uint8)
    colors=np.zeros((h,w,3),dtype=np.uint8)
    paint(v,faces,light,rgb('3985AE' if axial else '119D8E'),Z,ids,1,colors)
    e=np.zeros_like(Z)
    for axis in [0,1]:
        for shift in [-1,1]:e=np.maximum(e,abs(np.roll(Z,shift,axis=axis)-Z))
    mask=ids>0
    assert not (mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any())
    edge=(e>4.5)&mask
    colors[edge]=(colors[edge]*.40)
    shade=gaussian_filter(mask.astype(np.float32),6*S)
    shade=np.roll(shade,(5*S,2*S),(0,1))
    colors[~mask]=rgb(pale[1:])*(1-.17*shade[~mask,None])
    im.paste(Image.fromarray(colors),(x*S-w//2,y*S-h//2))

rect(0,0,W,132,navy)
txt(55,26,'One shaft, eight pocket geometries',47,True,'white')
txt(57,88,'All drums shown at the same scale    /    44 mm diameter    /    29.6 mm long    /    D-shaped through bore',24,False,'#C1E4E8')
rect(0,132,W,138,teal)
def band(y,num,title,s):
    rect(0,y,W,y+67,'white')
    rect(52,y+12,103,y+54,teal)
    txt(77,y+22,num,21,True,'white','mt')
    txt(123,y+19,title,30,True)
    txt(1744,y+22,s,23,False,slate,'rt')
band(138,'01','Three-drum set','Two upright pockets and one lengthwise pocket')
band(649,'02','Five extensions','Three upright pockets and two lengthwise pockets')
for n,row in enumerate(data):
    k=row['drum']
    x=200+350*(n+1 if n<3 else n-3)
    y=356 if n<3 else 867
    axial=row['orientation']=='Lengthwise'
    color=blue if axial else teal
    draw_drum(k,x,y,axial)
    txt(x,y+153,k+'   /   '+row['orientation'],26,True,color,'mt',342)
    dims=[float(row[field]) for field in ('span_mm','width_mm','depth_mm','guide_gap_mm')]
    txt(x,y+192,' × '.join(f'{v:.2f}' for v in dims[:3])+' mm',24,True,navy,'mt',342)
    txt(x,y+232,f'Guide gap   {dims[3]:.2f} mm',22,False,slate,'mt',342)
for x,title,lines,color in [
    (54,'Upright',['The longest dimension','points into the pocket.','The narrow span runs','along the shaft.'],teal),
    (1456,'Lengthwise',['The longest dimension','runs along the shaft.','The shallow pocket','supports the broad face.'],blue)]:
    rect(x,316,x+53,323,color)
    txt(x,345,title,30,True,color)
    for i,line in enumerate(lines):txt(x,401+33*i,line,22,False,slate,limit=310)
rect(0,1161,W,H,navy)
txt(54,1183,'Pocket dimensions     /     Axial span  ×  floor width  ×  depth at center',24,True,'white')
txt(1746,1185,'Guide plates omitted     /     Unprinted inspection models',22,False,'#C1E4E8','rt')
dest=path.parent/f'drum_comparison_{stamp}.png'
with dest.open('xb') as f:im.resize((W,H),Image.Resampling.LANCZOS).save(f,format='PNG')
print(dest)

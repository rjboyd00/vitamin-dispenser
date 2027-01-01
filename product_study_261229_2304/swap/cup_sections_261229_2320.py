"""Render the saved exploded STEP in a headless orthographic software rasterizer."""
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
S=2
W,H=1600*S,1000*S
navy='#143347'
slate='#3B576A'
teal='#00776E'
root=Path(__file__).resolve().parent
path=Path(sys.argv[1]) if len(sys.argv)>1 else sorted(root.glob('fill_cup_*/round_with_cup_*.step'))[-1]
tag=datetime.now().strftime('%y%m%d_%H%M')
asm=cq.Assembly.load(str(path))
parts={name.split('/')[-1]:s.moved(loc) for s,name,loc,col in asm}
palette=dict(front='2C607A',rear='28506A',shaft='F7AB21',rotor_far10='0B9E8C',left='AFC0C6',right='D1DDE1')
palette.update(cup='4FA1C3',lid='175C81',edge_far5='0B9E8C')
panels=[]
for ix,(camera,horiz,clip) in enumerate([([.47,-1,.43],[1,.47,0],None),([0,-1,0],[1,0,0],cq.Solid.makeBox(160,100,240,(-80,0,-60))),([1,0,0],[0,1,0],cq.Solid.makeBox(100,160,240,(-100,-80,-60)))]):
    cam=unit(camera)
    hor=unit(horiz)
    W,H=520*S,646*S
    up=np.cross(cam,hor)
    R=np.stack([hor,-up,cam])
    data={}
    for k,part in parts.items():
        if clip is not None:
            part=part.intersect(clip)
            if len(part.Solids())==0:continue
        v,f=part.tessellate(.03,.06)
        verts=np.asarray([p.toTuple() for p in v])
        faces=np.asarray(f)
        a,b,c=verts[faces].transpose(1,0,2)
        normals=np.cross(b-a,c-a)
        normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
        light=.56+.4*np.maximum(0,normals@unit([-.38,-.8,1]))+.23*np.maximum(0,normals@unit([.84,.1,1]))
        data[k]=(verts@R.T,faces,light)
    p=np.vstack([t[0] for t in data.values()])
    center=(p.max(0)+p.min(0))*.5
    scale=min(485/np.ptp(p[:,0]),618/np.ptp(p[:,1]))*S
    Z=np.full((H,W),-1e8,dtype=np.float32)
    ids=np.zeros_like(Z,dtype=np.uint8)
    colors=np.zeros((H,W,3),dtype=np.uint8)
    for n,(k,(v,f,l)) in enumerate(data.items()):
        v=(v-center)*scale+[260*S,323*S,0]
        paint(v,f,l,rgb(palette.get(k,'F86743')),Z,ids,n+1,colors)
    e=np.zeros_like(Z)
    for a in [0,1]:
        e=np.maximum(e,abs(np.roll(Z,1,axis=a)-Z))
        e=np.maximum(e,abs(np.roll(Z,-1,axis=a)-Z))
    mask=ids>0
    edges=(e>5.0)&mask
    colors[edges]=(colors[edges]*.50)
    shade=np.roll(gaussian_filter(mask.astype(np.float32),9*S),7*S,axis=0)
    colors[~mask]=np.array([245,249,249])*(1-.15*shade[~mask,None])

    panels.append(Image.fromarray(colors))
im=Image.new('RGB',(1600*S,1000*S),(245,249,249))
for i,v in enumerate(panels):im.paste(v,((20+i*520)*S,123*S))
draw=ImageDraw.Draw(im)
def rect(a,b,c,d,col):draw.rectangle((a*S,b*S,c*S,d*S),fill=col)
def txt(x,y,s,font=26,bold=False,col=navy):
    f=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    face=ImageFont.truetype(str(f),font*S)
    draw.text((x*S,y*S),s,font=face,fill=col,anchor='lt')
rect(0,0,1600,124,navy)

txt(57,24,'Removable fill cup    /    Round test fixture',44,True,'white')
txt(58,82,'40 mm reservoir    •    28 mm neck    •    5.10 mm guide gap    •    Smaller pocket installed',23,False,'#C1E4E8')
rect(0,119,1600,124,teal)
rect(0,774,1600,1000,'white')
for x,title,lines in [(57,'Assembled',['The lid lifts off. The cup rests on both','walls and both covers. External clamps','hold it down during a test.']),
    (570,'Front section',['The blue flange closes the shoulders','beside the neck. The stepped wall','directs pieces toward the drum.']),
    (1081,'Side section',['The lips narrow the opening to 23.8 mm','front to back. The guide wedges lead','to the green drum.'])]:
    txt(x,804,title,27,True,teal)
    for i,line in enumerate(lines):txt(x,849+29*i,line,22,False,slate)
rect(57,945,1542,947,'#CBDBDD')
txt(57,962,'Sections through the shaft center.   •   Screws and clamps omitted.   •   Inert fit study only.   •   Physical testing pending.',20,False,slate)
im=im.resize((1600,1000),Image.Resampling.LANCZOS)
dest=root/f'cup_sections_{tag}.png'
with dest.open('xb') as f:im.save(f,format='PNG')
print(dest)

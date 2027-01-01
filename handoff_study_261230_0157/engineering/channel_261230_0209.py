"""Create a simplified H24 reference assembly showing the internal feed surfaces."""
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)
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
import math,json,itertools
palette=dict(channel='91BCCA',roof='777EC3',drum='108C81',gauge='FFBE47',reference='FFBE47')

def ring(v):
    return cq.Wire.makePolygon(v,close=True)
def poly(v,y0,y1):
    return cq.Workplane('XZ',origin=(0,y1,0)).polyline([tuple(k) for k in v]).close().extrude(y1-y0).val()
def capsule(r,length):
    h=length/2-r
    body=cq.Solid.makeCylinder(r,2*h,(0,-h,0),(0,1,0))
    tips=[cq.Solid.makeSphere(r,(0,k*h,0),(0,k,0)) for k in (-1,1)]
    return body.fuse(*tips).clean()

def build(c):
    h=c['lane']/2
    b=c['span']/2
    g,L,t,z=c['grade'],c['toe_len'],c['toe_grade'],c['lip_z']
    flat=c['flat_half']
    ramp=c['bank']
    knee=-h-L
    def bed(y):return z+max(-h-y-L,0)*g+min(-h-y,L)*t
    def section(y):
        a=bed(y)
        top=a+ramp*(16-flat)
        return ring([(x,y,v) for x,v in [(-16,23),(16,23),(16,top),(flat,a),(-flat,a),(-16,top)]])
    wires=[section(v) for v in sorted(set([-73.2,knee,-h]))]
    trough=cq.Solid.makeLoft(wires,ruled=True)
    roof=[]
    for (i,a),(j,b2) in zip(c['roof_path'],c['roof_path'][1:]):
        for v in ([i,knee] if i<knee<j else [i]):
            roof.append((v,bed(v)+a+(b2-a)*(v-i)/(j-i)))
    roof.append((-h,z+c['gap_z']))
    # Only the lower 3 mm of the fixed cover are retained to expose the shape.
    tracing=roof+[(v,a+3) for v,a in roof[::-1]]
    roofsolid=cq.Workplane('YZ',origin=(-16,0,0)).polyline(tracing).close().extrude(32).val()
    if c['fence']:
        f=c['fence']
        a=c['right'][0][0]+c['fence_gap']
        for s in (-1,1):
            footprint=[(s*a,-h),(s*(a+5),-h-f),(s*16,-h-f),(s*16,-h)]
            slab=cq.Workplane('XY',origin=(0,0,23)).polyline(footprint).close().extrude(45).val()
            # Bound the fins at the upper skin of the local roof.
            top_path=[(v,a+3) for v,a in roof]+[(-h,22),(-40,22)]
            cap=cq.Workplane('YZ',origin=(-17,0,0)).polyline(top_path).close().extrude(34).val()
            trough=trough.fuse(slab.intersect(cap)).clean()
    roofsolid=roofsolid.cut(trough).clean()
    drum=cq.Solid.makeCylinder(22,29.6,(0,-14.8,0),(0,1,0)).cut(poly(c['cut'],-b,b)).clean()
    r=c['diameter']/2
    p=capsule(r,c['length'])
    seated=p.translate((0,0,c['seat']+r))
    y=-54
    raised=max(r*math.hypot(1,g),r*math.sqrt(1+g*g+ramp*ramp)-ramp*flat)+.10
    example=p.rotate((0,0,0),(1,0,0),-math.degrees(math.atan(g))).translate((0,y,bed(y)+raised))
    return dict(channel=trough,roof=roofsolid,drum=drum,gauge=seated,reference=example)

def verify(parts):
    for name,s in parts.items():assert s.isValid() and len(s.Solids())==1,name
    for a,b in itertools.combinations(parts,2):
        if parts[a].distance(parts[b])<.0001:
            v=parts[a].intersect(parts[b]).Volume()
            assert v<1e-5,(a,b,v)

def export(c,stem):
    asm=cq.Assembly(name=c['name'].replace('-','_')+'_H24')
    parts=build(c)
    verify(parts)
    for k,s in parts.items():
        asm.add(s,name=k,color=cq.Color(*(rgb(palette[k])/255.)))
    path=root/f'{stem}.step'
    assert not path.exists()
    asm.export(str(path))
    after={name.split('/')[-1]:shape.moved(loc) for shape,name,loc,col in cq.Assembly.load(str(path))}
    assert set(after)==set(parts)
    verify(after)
    for k,s in after.items():
        assert abs(s.Volume()-parts[k].Volume())<.002
    print(path,'five verified solids',flush=True)
    return after

def view(parts,section):
    if section:
        cam=unit([1,.18,.19])
        hor=unit([-.18,1,0])
    else:
        cam=unit([1,.68,1.85])
        hor=unit([-.68,1,0])
    R=np.stack([hor,-np.cross(cam,hor),cam])
    W,H=800*S,696*S
    data={}
    cut=cq.Solid.makeBox(42,160,180,(-42,-95,-40))
    for k,s in parts.items():
        if not section and k=='roof':continue
        if section and k in ['channel','roof','drum']:s=s.intersect(cut)
        v,f=s.tessellate(.03,.068)
        v=np.array([p.toTuple() for p in v]);f=np.array(f)
        a,b,c=v[f].transpose(1,0,2)
        normals=np.cross(b-a,c-a)
        normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1.e-9)
        light=.46+.5*np.maximum(0,normals@unit([-.34,.12,1]))+.30*np.maximum(0,normals@unit([.91,.5,.3]))
        data[k]=(v@R.T,f,light)
    p=np.vstack([d[0] for d in data.values()])
    center=(p.max(0)+p.min(0))/2
    factor=min((W-72*S)/np.ptp(p[:,0]),(H-38*S)/np.ptp(p[:,1]))
    Z=np.full((H,W),-1.e8,dtype=np.float32)
    ids=np.zeros((H,W),np.uint8)
    colors=np.zeros((H,W,3),np.uint8)
    for i,(k,(v,f,l)) in enumerate(data.items()):
        paint((v-center)*factor+[W/2,H/2,0],f,l,rgb(palette[k]),Z,ids,i+1,colors)
    edges=np.zeros_like(Z)
    for a in [0,1]:
        edges=np.maximum(edges,abs(np.roll(Z,1,axis=a)-Z))
        edges=np.maximum(edges,abs(np.roll(Z,-1,axis=a)-Z))
    mask=ids>0
    colors[(edges>5)&mask]=(colors[(edges>5)&mask]*.54)
    shadow=np.roll(gaussian_filter(mask.astype('float32'),8*S),7*S,axis=0)
    colors[~mask]=np.array([244,248,249])*(1-.15*shadow[~mask,None])
    return Image.fromarray(colors)

def render(c,out,parts):
    im=Image.new('RGB',(1600*S,975*S),(244,248,249))
    for i in range(2):im.paste(view(parts,i),(800*i*S,105*S))
    d=ImageDraw.Draw(im)
    def text(x,y,s,pt,bold=False,col=navy):
        font=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
        if not font.exists():font=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
        f=ImageFont.truetype(str(font),pt*S)
        d.text((S*x,S*y),s,font=f,fill=col,anchor='lt')
    def rect(x,y,a,b,color):d.rectangle((x*S,y*S,a*S,b*S),fill=color)
    rect(0,0,1600,97,navy)
    rect(0,96,1600,101,teal)
    text(38,29,f"{c['name']}   /   H24 feed path",38,True,'white')
    text(769,36,'Size 00 reference capsules   ·   Ø 44 mm drum   ·   Static inspection',24,False,'#C3DFE3')
    rect(799,124,801,775,'#D7E3E5')
    rect(0,801,1600,975,'white')
    text(40,829,'Open view',29,True,teal)
    text(40,874,'The cover is hidden to expose the banks and exit lip.',23)
    text(834,829,'Section along the shaft',29,True,teal)
    text(834,874,'Purple shows the fixed cover’s lower 3 mm.',23)
    rect(40,921,1560,923,'#CEDDDE')
    text(40,940,'Illustrative positions. The bottle, shaft hardware, guides at the opening, and surrounding housing are omitted.',21,False,'#486576')
    outpath=root/(out+'.png')
    with outpath.open('xb') as f:im.resize((2000,1219),Image.Resampling.LANCZOS).save(f,format='PNG')
    print(outpath,flush=True)

if __name__=='__main__':
    for arg in sys.argv[1:]:
        c=json.loads(Path(arg).read_text())['H24']['config']
        tag=datetime.now().strftime('%y%m%d_%H%M')
        stem="channel_"+c['name'].lower().replace('-','_')+'_'+tag
        parts=export(c,stem)
        render(c,stem,parts)

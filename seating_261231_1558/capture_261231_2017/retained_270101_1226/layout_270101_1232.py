"""Offscreen CAD view of the five separately modeled solids and an axial cut."""
from capture_270101_1228 import *
from PIL import Image,ImageDraw,ImageFont
from numba import njit
@njit
def raster(points,triangles,shades,zbuf,pixels):
    for j,face in enumerate(triangles):
        a,b,c=points[face[0]],points[face[1]],points[face[2]]
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-8:continue
        for y in range(max(0,int(min(a[1],b[1],c[1]))),min(len(pixels),int(max(a[1],b[1],c[1]))+1)):
            for x in range(max(0,int(min(a[0],b[0],c[0]))),min(len(pixels[0]),int(max(a[0],b[0],c[0]))+1)):
                w=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
                q=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
                r=1-w-q
                if min(w,q,r)<-1.e-6:continue
                z=w*a[2]+q*b[2]+r*c[2]
                if z>zbuf[y,x]:
                    zbuf[y,x]=z;pixels[y,x]=shades[j]

def unit(v):return np.asarray(v,dtype=float)/np.linalg.norm(v)
def view(objects,w,h,cam,center,scale,cut=False):
    eye=unit(cam);hor=unit(np.cross([0,0,1],eye));up=np.cross(eye,hor)
    transform=np.stack([hor,-up,eye])
    pixels=np.full((h*2,w*2,3),255,np.uint8)
    depth=np.full((h*2,w*2),-1.e6)
    for key,solid in objects.items():
        v,f=solid.tessellate(.01,.045)
        pts=(np.array([p.toTuple()for p in v])-center)@transform.T*scale*2+[w,h,0]
        tris=pts[np.array(f)]
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-10)
        rgb=np.array(list(bytes.fromhex(COLORS[key])))
        brightness=.55+.55*np.maximum(0,normals@unit([.22,.53,-.92]))+.12*np.abs(normals[:,2])
        if cut:
            brightness=np.where(np.abs(tris[:,:,2]).max(1)<1e-5,1.,brightness*.69)
        shades=np.clip(rgb[None,:]*brightness[:,None],0,255).astype(np.uint8)
        raster(pts,np.array(f),shades,depth,pixels)
    return Image.fromarray(pixels)
def read(n):
    ass=cq.Assembly.load(str(HERE/f'assembly_{n}_{STAMP}.step'))
    return {n.split('/')[-1]:s.moved(loc)for s,n,loc,c in ass}
def opened(p):return {k:s.translate((0,0,20) if k=='insert'else(0,-33,0)if k=='bolt'else(0,25,0)if k=='nut'else(0,0,0)) for k,s in p.items()}
def section(p):return {k:s.intersect(box([-50,0],[-55,55],[2.5,25]))for k,s in p.items()}

ink='#183444';muted='#4C6474';teal='#076F72';orange='#A44511'
image=Image.new('RGB',(3200,2170),'#F1F5F6')
draw=ImageDraw.Draw(image)
def text(x,y,t,size=18,color=ink,bold=True,align='lm'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size*2)
    assert f.getlength(t)<=2*(1600-x) if align=='lm' else True,t
    draw.text((2*x,2*y),t,font=f,fill=color,anchor=align)
def paste(p,x,y):image.paste(p,(int(x*2),int(y*2)))
def panel(x,y,w,h):
    draw.rounded_rectangle((x*2,y*2,(x+w)*2,(y+h)*2),26,fill='white')
def line(a,b,color=ink):
    draw.line([tuple(2*x for x in v)for v in (a,b)],fill=color,width=3)
text(38,45,'One drum, two captured inserts',38)
text(38,94,'The screw passes through a tongue below the shelf. A recessed hex nut prevents the screw from pulling through the drum.',22,muted,False)
panel(26,135,754,768)
panel(800,135,774,768)
text(51,171,'Exploded assembly',23)
text(829,171,'Side sections through the shaft center',23)
text(51,207,'Drive shaft in place   /   Change inserts off the machine',17,muted,False)
t=read('triangle15')
paste(view(opened(t),726,595,[1.20,-.85,.89],[0,-4,10],8.05),41,232)
for x,y,label,key in [(48,856,'Rotor','rotor'),(169,856,'Insert','insert'),(297,856,'M3 × 25 bolt','bolt'),(475,856,'Locknut','nut'),(617,856,'D shaft','shaft')]:
    draw.rounded_rectangle((x*2,y*2-17,x*2+34,y*2+17),4,fill='#'+COLORS[key]);text(x+26,y,label,17)
for k,(case,name)in enumerate([('round9','9 mm round   /   3.6 mm thick'),('triangle15','15 × 7 mm triangle   /   4.4 mm thick')]):
    top=216+326*k
    text(833,top,name,20,orange)
    parts=read(case)
    paste(view(section(parts),726,270,[1,0,0],[0,0,12.25],13.15,True),821,top+16)
    text(836,top+81,'Shelf',17)
    line((889,top+81),(1066,top+101))
    text(833,top+206,'Socket head',17,teal)
    line((943,top+206),(1007,top+205))
    text(1535,top+204,'Locknut',17,teal,True,'rm')
    line((1454,top+204),(1353,top+200))
    text(1535,top+243,'Shaft flat',16,muted,True,'rm')
    line((1454,top+244),(1357,top+257))
text(35,946,'Service clearance',21,teal)
text(35,981,'The screw and nut sit inside the end faces. The tongue is trapped even if the assembly turns upside down.',20,ink,False)
text(35,1017,'Fit study only. Check the real screw, nut, walls, runout, and insert lift before motor use. The carrier needs two rail notches and journal holes.',19,muted,False)
text(35,1052,'Thread envelopes are simplified. The upper fixed block and the carrier are hidden in these views.',17,muted,False)
image.resize((1600,1085),Image.Resampling.LANCZOS).save(HERE/'retention_270101_1232.png')

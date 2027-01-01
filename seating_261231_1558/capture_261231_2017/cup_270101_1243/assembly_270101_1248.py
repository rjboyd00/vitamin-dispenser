"""Reference rendering of real CAD, plus scaled sections. Rasterizer from retained layout."""
from weigh_270101_1246 import HERE, Cup, np
from PIL import Image, ImageDraw, ImageFont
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
COLORS=dict(cup='298C86',seat='E99E32',pan='7A90A3')
img=Image.new('RGB',(3200,1930),'#F0F4F5')
d=ImageDraw.Draw(img)
navy='#173749'
gray='#506B7B'
teal='#137E79'
lime='#94D6BF'
blue='#819DAF'
gold='#C2771A'
def label(x,y,t,k=18,c=navy,bold=True,anchor='lm'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if bold else '')+'.ttf',k*2)
    d.text((x*2,y*2),t,c,font=f,anchor=anchor)
def line(x1,y1,x2,y2,c=navy,wd=3):
    d.line((x1*2,y1*2,x2*2,y2*2),fill=c,width=wd)
def rect(x,y,u,v,c):
    d.rectangle((x*2,y*2,u*2,v*2),fill=c)
def dot(x,y,c,r=5):
    d.ellipse((2*(x-r),2*(y-r),2*(x+r),2*(y+r)),fill=c)
label(34,45,'A removable cup for checking the count',37)
label(35,93,'The cup sits on a separate scale. After the feed stops and the reading settles, lift the cup 1.5 mm and withdraw it to the right.',22,gray,False)
for x,w in [(25,516),(558,558),(1133,442)]:
    d.rounded_rectangle((x*2,269,(x+w)*2,1496),23,'white')
label(45,172,'Exploded view',22)
label(45,207,'One printed cup on a flat weighing pan',17,gray,False)
p=Cup().parts()
render=view(dict(cup=p['rigid'].translate((0,0,8)),seat=p['seat'],pan=p['pan'].translate((0,0,-8))),488,410,[.91,-1.14,1.15],[0,0,-50],5.15)
img.paste(render,(78,466))
for j,(key,name)in enumerate([('cup','Cup'),('seat','Locator'),('pan','Scale pan')]):
    x=57+139*j
    dot(x,680,'#'+COLORS[key],7)
    label(x+16,680,name,17)
label(46,718,'The locator attaches only to the weighing pan.',17,gray,False)
label(580,172,'Outlet section',22)
label(580,207,'Standard cup with optional 1 mm liner',17,gray,False)
def X(x):return 834+x*7.9
def Y(z):return 226+(-z-10)*7.9
def bar(x1,x2,z1,z2,color):
    rect(X(x1),Y(z2),X(x2),Y(z1),color)
import math
def path(points,col):
    d.polygon([(2*X(x),2*Y(z))for x,z in points],fill=col)
path([(x,-math.sqrt(22**2-x*x))for x in np.linspace(-18,18,101)],'#304F60')
label(834,264,'Drum sweep',16,'white',True,'mm')
for a,b in [(-31,-7),(7,31)]:bar(a,b,-31,-21.3834,'#A6BBC6')
for a,b in [(-19.6,-18),(18,19.6)]:bar(a,b,-59,-35,teal)
bar(-19.6,19.6,-61,-59,teal)
bar(-18,18,-59,-58,lime)
bar(-24,24,-64,-61,blue)
for a,b in [(-22,-20),(20,22)]:bar(a,b,-61,-60,'#EE9E35')
label(X(0),Y(-26.8),'14 mm',17,navy,True,'mm')
label(X(-19),Y(-26.8),'Housing',17,navy,True,'mm')
line(X(21),Y(-31),X(21),Y(-35))
for z in [-35,-31]:line(X(20),Y(z),X(22),Y(z))
label(X(22.5),Y(-33),'4 mm',17)
for z in (-35,-58):line(X(-17.2),Y(z),X(-14.8),Y(z),teal)
line(X(-16),Y(-35),X(-16),Y(-58),teal)
label(X(-14.5),Y(-47),'23 mm deep',17,teal)
for z in (-33,-36,-39,-42,-45,-48,-51,-54):line(X(4),Y(z),X(4),Y(z-1.5),navy,4)
line(X(4),Y(-56),X(2.9),Y(-54.6),navy,4)
line(X(4),Y(-56),X(5.1),Y(-54.6),navy,4)
label(X(0),677,'Pan at Z −61 mm',17,navy,True,'mm')
label(580,718,'The liner replaces 1 mm of the 3 mm base.',17,gray,False)
label(1155,172,'Looking down',22)
label(1155,207,'36 × 46 mm clear opening',17,gray,False)
def plan(a,b,c):rect(1354-7.2*a,440-7.2*b,1354+7.2*a,440+7.2*b,c)
plan(24,29,blue);plan(22,27,'#E89B27');plan(20,25,'white');plan(19.6,24.6,teal);plan(18,23,'#D2EFEB');plan(7,15.2,'#304F60')
label(1354,423,'14 ×',19,'white',True,'mm')
label(1354,451,'30.4',19,'white',True,'mm')
label(1354,498,'outlet',15,'white',False,'mm')
line(1300,684,1410,684,navy,4)
for y in [676,692]:line(1410,684,1398,y,navy,4)
label(1354,718,'Withdraw 64 mm in +X',17,gray,False,'mm')
label(32,792,'Use the shallow cup first for short, inert blanks.',24,teal)
label(33,836,'If a single blank could stand above the 23 mm rim, try the 33 mm cup with the scale 10 mm lower. Check for extra bounce.',21,navy,False)
label(33,884,'Empty and inspect before taring. Stop on unexpected mass, a late drop, or contact between the scale and the feeder.',20,navy,False)
label(33,927,'Fit study only. Pan dimensions are placeholders. Physical capture, weighing precision, and the absence of late drops remain unverified.',18,gray,False)
with (HERE/'assembly_270101_1248.png').open('xb')as f:img.resize((1600,965),Image.Resampling.LANCZOS).save(f,format='png')

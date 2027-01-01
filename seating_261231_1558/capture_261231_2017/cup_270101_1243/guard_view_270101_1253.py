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
from guard_270101_1252 import guard
from bed_270101_1251 import build
COLORS=dict(cup='36A58E',collar='355A74',slide='EE9C38',bolt='A3462B',nut='9E4629',bed='2A9788')
img=Image.new('RGB',(3200,1910),'#F0F4F5')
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
def paste(obj,cam,center,x,y,w,h,scale):
    img.paste(view(obj,w,h,cam,center,scale),(x*2,y*2))
label(32,44,'A mechanical stop for the weigh cup',37)
label(34,93,'The blue collar attaches to the feeder. The green cup rests on the scale, clear of the collar. A cross screw locks the orange slide.',21,gray,False)
for x in [24,815]:d.rounded_rectangle((x*2,266,(x+761)*2,1200),24,'white')
objects=guard()
objects['cup']=Cup().parts()['rigid']
label(48,167,'Locked during testing',23)
label(839,167,'Open for hand removal',23)
paste(objects,[1.15,-.90,1.08],[0,0,-45],38,195,726,317,4.30)
label(49,536,'The slide blocks lateral motion. The model leaves 1.1 mm',18)
label(49,565,'of air around the cup at nominal alignment.',18,gray,False)
open_use={k:s for k,s in objects.items() if k in ('collar','cup','slide')}
open_use['slide']=open_use['slide'].translate((0,-60,0))
open_use['cup']=open_use['cup'].translate((64,0,1.5))
paste(open_use,[.36,-1.1,1.65],[34,-26,-43],827,189,737,326,2.3)
label(839,536,'Isolate power. Remove the screw and pull the slide 60 mm.',18)
label(839,565,'Lift the cup 1.5 mm and move it 64 mm to the right.',18,gray,False)
d.rounded_rectangle((48,1230,3152,1868),24,'white')
label(50,654,'Separate fix for the gap below the stairs',23)
label(50,700,'A stepped lip under the shaft closes a 2.475 mm escape route.',19,gray,False)
label(50,738,'Inspect the lip for trapped blanks before the next trial.',19,gray,False)
label(50,793,'The long raised rib fits the rear wall shifted back 4.75 mm.',19,gray,False)
label(50,832,'Each moving blade has 0.40 mm nominal side clearance.',19,gray,False)
label(50,890,'Fit study for inert blanks. Frame, wiring, and optical heads omitted.',17,teal)
bed=build()[0]['bed_spine']
paste({'bed':bed},[-1.,.58,.43],[0,-48,8],808,628,742,286,6.05)
with (HERE/'guard_view_270101_1253.png').open('xb')as out:img.resize((1600,955),Image.Resampling.LANCZOS).save(out,format='png')

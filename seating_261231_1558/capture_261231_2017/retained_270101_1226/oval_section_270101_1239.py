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
from oval_270101_1238 import specimen, Catalog, STAMP as OVAL
from math import sqrt
def draw_diagram():
    parts, row, _=specimen()
    item=parts['insert']
    img=Image.new('RGB',(3000,1460),'#EDF3F5')
    d=ImageDraw.Draw(img)
    navy='#183847'
    muted='#415C6D'
    teal='#00776E'
    ink='#A2420B'
    def label(x,y,txt,k=18,col=navy,bold=True,anchor='lm'):
        font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if bold else '')+'.ttf',k*2)
        d.text((2*x,2*y),txt,fill=col,font=font,anchor=anchor)
    label(33,41,'Oval 7962    /    The narrow channel still admits a tablet on edge',32)
    label(34,84,'The same 14.28 × 5.72 × 4.66 mm catalog model rests on the shelf in both examples. The curves show the nominal drum boundary.',20,muted,False)
    for x in [25,517,1009]:
        d.rounded_rectangle([x*2,238,(x+466)*2,1228],25,'white')
    render=view({'insert':item},451,374,[.85,-1.7,1.13],[0,0,15.2],15.2)
    img.paste(render,(64,378))
    label(48,151,'Two integral ribs',22,ink)
    label(48,582,'1.195 mm each    /    6.77 mm clear',19)
    v=Catalog().vertices(7962).astype(float)
    x,t,l=v.T
    for j,(a,b) in enumerate([(x,-t),(t,x)]):
        label(539+492*j,151,['Flat','On edge'][j],22,teal)
        ox=750+j*492
        def pt(x,z):return ((ox+40*x)*2,(519-(z-14.6)*40)*2)
        def poly(coords,col):d.polygon([pt(*coord) for coord in coords],fill=col)
        crop=[(-4.58,14.55),(4.58,14.55),(4.58,21.28),(3.385,21.28),(3.385,row.floor),(-3.385,row.floor),(-3.385,21.28),(-4.58,21.28)]
        poly(crop,'#EF8439')
        points=np.array([a,b-b.min()+row.floor]).T
        poly(points[ConvexHull(points).vertices],'#4BADA1')
        d.line([pt(u,sqrt(22**2-u**2))for u in np.linspace(-5.1,5.1,200)],fill=navy,width=5)
        radius=np.linalg.norm(points,axis=1).max()
        label(ox,581,f'{22-radius:.3f} mm inside the radius',19,navy,'yes','mm')
    label(33,652,'With 0.295 mm of axis offset, the edge pose can extend 0.156 mm beyond the nominal radius.',23,ink)
    label(33,695,'Geometric projections only. The cutaway hides the rotor, end block, and hardware. Physical retention and discharge still need testing.',19,muted,False)
    with (HERE/f'oval_section_{OVAL}.png').open('xb')as out:img.resize((1500,730),Image.Resampling.LANCZOS).save(out,format='png')
if __name__=='__main__':draw_diagram()

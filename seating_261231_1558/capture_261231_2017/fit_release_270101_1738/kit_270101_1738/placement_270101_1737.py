"""Check explicit flat and edge placements, then draw the exported meshes at the test poses."""
from pathlib import Path
import numpy as np
import trimesh,json
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
gauge=trimesh.load_mesh(D/'gauge_270101_1736.stl')
blank=trimesh.load_mesh(D/'replica_print_two_270101_1736.stl')
v=blank.vertices.copy()
v[:,2]-=2.05
t=np.radians(7.177234000388531)
def cases(k):
    if k=='flat':return [v+[0,37.95,2.05]]
    if k=='across':return [v[:,[2,1,0]]*[-1,1,1]+[x,37.93,3.7]for x in [-2.10,2.10]]
    return [v[:,[0,2,1]]*[1,-1,1]+[0,y,3.7]for y in [35.42,39.62]]
report=[]
for i,root in enumerate([33.23670637131943,34.]):
    for position in ('flat','along','across'):
        pair=cases(position)
        x,y,z=np.vstack(pair).T
        # y >= root suffices for every point. Maximum radial norm is at a vertex.
        margins=[float(y.min()-root),float(42-np.hypot(x,y).max()),float((y*np.sin(t)-np.abs(x)*np.cos(t)).min())]
        if position!='flat':
            axis=0 if position=='across'else 1
            margins.append(float(pair[1][:,axis].min()-pair[0][:,axis].max()))
        assert min(margins)>.09 or (i==1 and position=='along' and np.hypot(x,y).min()<root)
        assert abs(z.min())<1e-5
        report.append(dict(dots=i+1,pose=position,inner_lower_bound_mm=margins[0],outer_mm=margins[1],
                           side_mm=margins[2],separation_mm=margins[3]if len(margins)>3 else None))
with (D/'placement_270101_1737.json').open('x')as f:json.dump(report,f,indent=2)
# Direct orthographic projection with a depth buffer. Backing is 2 mm thick.
size=(2700,1280)
paper=(246,245,238)
buf=np.full((size[1],size[0]),-1e4)
img=np.empty((size[1],size[0],3),dtype=np.uint8);img[:]=paper
cam=np.array([.20,-.77,.92]);cam/=np.linalg.norm(cam)
u=np.cross([0,0,1],cam);u/=np.linalg.norm(u)
up=np.cross(cam,u)
rot=np.stack([u,-up,cam],axis=1)
light=np.array([-.45,-.55,.76]);light/=np.linalg.norm(light)
def solid(points,tri,col):
    p=(points-[23,9.5,4.8])@rot*36+[1350,668,0]
    for face in tri:
        a,b,c=points[face]
        n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
        if n@cam<=0:continue
        q=p[face]
        x1,y1=np.maximum(q[:,:2].min(0).astype(int),0)
        x2,y2=np.minimum(np.ceil(q[:,:2].max(0)).astype(int)+1,size)
        if x2<=x1 or y2<=y1:continue
        yy,xx=np.mgrid[y1:y2,x1:x2]
        xx=xx-q[0,0];yy=yy-q[0,1]
        (dx,dy,dz),(ex,ey,ez)=q[1:]-q[:1]
        det=dx*ey-dy*ex
        if abs(det)<1e-10:continue
        s=(xx*ey-yy*ex)/det;w=(yy*dx-xx*dy)/det
        z=q[0,2]+s*dz+w*ez
        region=buf[y1:y2,x1:x2]
        mask=(s>=-1e-6)&(w>=-1e-6)&(s+w<=1.000001)&(z>region)
        region[mask]=z[mask]
        rgb=np.array(col)*(.53+.48*max(0,n@light))
        if col[0]==95 and n[2]>.99 and abs(a[2]-2)<.01:rgb=np.array([165,195,193])
        img[y1:y2,x1:x2][mask]=rgb.clip(0,255)
solid(gauge.vertices,gauge.faces,(95,157,170))
for i,k in enumerate(['along','across']):
    for pts,col in zip(cases(k),[(242,164,64),(211,94,56)]):
        solid(pts+[11.5+23*i,-27,2],blank.faces,col)
im=Image.new('RGB',(1500,1040),paper)
im.paste(Image.fromarray(img).resize((1350,640),Image.Resampling.LANCZOS),(75,147))
d=ImageDraw.Draw(im)
ink='#17313b';green='#04776b'
def text(x,y,msg,n,c=ink,b=False):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf',n)
    d.text((x,y),msg,font=font,fill=c)
text(61,36,'FIT TEST     /     ROUND REPLICA 7311     /     46 × 19 × 11 mm',21,green,True)
text(61,77,'Why the shallower pocket still holds two',46,ink,True)
text(61,147,'Print one block and two replicas. Reuse the pair in both pockets as shown.',24)
for x,title,ex in [(62,'One dot    /    8.76 mm deep','Place one upright blank behind the other.'),(770,'Two dots    /    8.00 mm deep','Turn both 90° and place them side by side.')]:
    text(x,790,title,30,ink,True);text(x,848,ex,24)
d.rounded_rectangle((57,918,1443,1000),12,fill=ink)
text(82,944,'Nominal geometry only. Start with one flat blank in each pocket. Use inert replicas and never force a fit.',25,'white',True)
im.save(D/'placement_270101_1737.png')


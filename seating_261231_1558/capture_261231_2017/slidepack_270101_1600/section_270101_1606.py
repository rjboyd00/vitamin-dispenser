"""Draw the measured fixture and two sections from the same profiles as the solid model."""
from fixture_270101_1604 import *
from numba import njit
from PIL import Image,ImageDraw,ImageFont
navy='#183448';dim='#496779';teal='#087D71';orange='#BC4D12';blue='#6487A4'
@njit
def draw_faces(tris,colors,d,p):
    for i,face in enumerate(tris):
        a,b,c=face
        det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(det)<1.e-9:continue
        for j in range(max(0,int(face[:,1].min())),min(p.shape[0],int(face[:,1].max())+1)):
            for k in range(max(0,int(face[:,0].min())),min(p.shape[1],int(face[:,0].max())+1)):
                u=((b[1]-c[1])*(k-c[0])+(c[0]-b[0])*(j-c[1]))/det
                v=((c[1]-a[1])*(k-c[0])+(a[0]-c[0])*(j-c[1]))/det
                if min(u,v,1-u-v)<-1e-7:continue
                z=a[2]*u+b[2]*v+c[2]*(1-u-v)
                if z>d[j,k]:
                    d[j,k]=z;p[j,k]=colors[i]
def unit(v):
    return np.array(v)/np.linalg.norm(v)
def render(parts,w=650,h=322):
    cam=unit([1.,-.44,1.54]);ex=unit(np.cross([0.,0.,1.],cam))
    transform=np.vstack((ex,-np.cross(cam,ex),cam))
    data=[]
    for s,c in parts:
        v,f=s.tessellate(.002,.025)
        tris=np.array([p.toTuple()for p in v])[f]
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        normals/=np.maximum(1.e-8,np.linalg.norm(normals,axis=1)[:,None])
        shade=.57+.53*np.maximum(0,normals@unit([.25,.3,.93]))+.07*abs(normals[:,1])
        colors=np.clip(shade[:,None]*np.frombuffer(bytes.fromhex(c),np.uint8)[None,:],0,255).astype(np.uint8)
        data.append((tris@transform.T,colors))
    points=np.concatenate([p for p,c in data]).reshape(-1,3)
    span=np.ptp(points,axis=0);mid=points.min(axis=0)+span*.5
    scale=min((w-10)/span[0],(h-10)/span[1])
    depth=np.full((2*h,2*w),-1.e12)
    pixels=np.full((2*h,2*w,3),255,np.uint8)
    for tris,colors in data:
        draw_faces((tris-mid)*scale*2+[w,h,0],colors,depth,pixels)
    return Image.fromarray(pixels)
def diagram():
    a=Coupon();img=Image.new('RGB',(2880,1840),'#EDF2F4')
    d=ImageDraw.Draw(img)
    def point(p):return tuple(round(2*v)for v in p)
    def label(x,y,t,size=18,col=navy,bold=False,anchor='lm'):
        font=ImageFont.truetype('Arial Bold.ttf' if bold else 'Arial.ttf',2*size)
        xy=point((x,y));bb=d.textbbox(xy,t,font=font,anchor=anchor)
        assert min(bb)>=0 and bb[2]<=img.width and bb[3]<=img.height,(bb,t)
        d.text(xy,t,fill=col,font=font,anchor=anchor)
    def poly(pts,col):d.polygon([point(p)for p in pts],fill=col)
    def line(pts,col=dim,width=1.2):d.line([point(p)for p in pts],fill=col,width=round(width*2))
    def tick(x,y,w=5):line([(x-w,y-w),(x+w,y+w)])
    def measure(x0,x1,y,y0,txt):
        line([(x0,y0),(x0,y),(x1,y),(x1,y0)])
        tick(x0,y);tick(x1,y);label(.5*(x0+x1),y-16,txt,17,navy,True,'mm')
    label(34,39,'Sliding floor   /   Fit test',35,navy,True)
    label(34,84,'17.70 mm raised V    •    Axial travel 16.355 mm    •    Inert test pieces only',20,dim)
    for i,(name,col)in enumerate([('Fixed frame',blue),('Stop and sides',teal),('Sliding plate',orange)]):
        x=859+184*i;d.ellipse(point((x,43,x+18,61)),fill=col)
        label(x+27,53,name,18,col,True)
    for i,title in enumerate(['01    Closed','02    Open']):
        x=28+704*i;d.rounded_rectangle(point((x,120,x+680,522)),radius=28,fill='white')
        label(x+20,151,title,24,navy,True)
        label(x+654,151,'Axis +Y  →',18,dim,False,'rm')
        parts=[(a.frame(),'7A9CB8'),(a.floor(handle=True).translate((0,a.travel*i,0)),'F08432'),(a.lid(),'138878')]
        img.paste(render(parts),point((x+15,179)))
    d.rounded_rectangle(point((28,540,588,888)),radius=28,fill='white')
    d.rounded_rectangle(point((606,540,1412,888)),radius=28,fill='white')
    label(50,570,'03    Across the pocket',23,navy,True)
    label(630,570,'04    Center section, closed',23,navy,True)
    def xz(x,z):return (309+33*x,790-(z-12.95)*17.0)
    # The two axes of the transverse view are deliberately scaled for readable dimensions.
    for s in (1,-1):
        poly([xz(s*x,z)for x,z in [(3.385,18.70),(4.58,18.70),(4.58,21.28),(3.385,21.28)]],teal)
    poly([xz(x,z)for x,z in [(-3.15,12.95),(3.15,12.95),(4.58,14.4),(4.58,17.70),(3.385,17.7),
        (3.385,18.35),(1.50,17.7),(-1.50,17.7),(-3.385,18.35),(-3.385,17.7),(-4.58,17.7),(-4.58,14.4)]],'#ED8031')
    measure(xz(-3.385,0)[0],xz(3.385,0)[0],625,647,'6.77 clear')
    line([xz(3.385,18.525),(474,698),(490,687)])
    label(521,673,'0.35',17,navy,True,'mm');label(521,693,'gap',15,dim,False,'mm')
    label(309,742,'3.00 flat',17,navy,True,'mm')
    label(309,765,'0.65 rise',16,navy,False,'mm')
    label(309,824,'Both side walls are 1.195 mm thick.',18,dim,False,'mm')
    label(309,855,'Vertical scale reduced for this view.',16,dim,False,'mm')
    def yz(y,z):return(922+16*y,818-(z-10)*14)
    def rect(y0,y1,z0,z1,col):poly([yz(y,z)for y,z in [(y0,z0),(y0,z1),(y1,z1),(y1,z0)]],col)
    rect(-14.8,-12.375,10,22,blue);rect(a.stop,19.2,10,12.95,blue)
    rect(a.stop,19.2,18.70,21.80,teal)
    rect(-12.2,19.2,12.95,17.7,'#ED8031');rect(19.2,26,12.95,20.60,'#ED8031')
    measure(yz(-12.375,10)[0],yz(a.stop,10)[0],634,656,'15.48 opening')
    label(857,671,'Pocket',16,dim,False,'mm')
    label(1095,674,'Stop',17,'white',True,'mm')
    label(1095,797,'Bearing',17,'white',True,'mm')
    label(1283,720,'Grip',17,navy,True,'mm')
    line([yz(-12.29,14.2),(687,776),(635,776)])
    label(652,746,'0.175',16,navy,True,'mm');label(652,763,'gap',15,dim,False,'mm')
    label(1008,852,'The hand grip sets the closed position against the rear of the frame.',18,dim,False,'mm')
    label(34,904,'Dimensions in millimetres. Feeder and moving jaws omitted. CAD fit only. The upright grip is optional.',16,dim)
    return img.resize((1440,920),Image.Resampling.LANCZOS)
if __name__=='__main__':
    with (ROOT/'sections_270101_1606.png').open('xb')as target:diagram().save(target,format='PNG')


"""Produce a two-view CAD drawing and shaft diagram from the bench solids."""
from export_270101_1703 import *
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

def render(parts,cam,up,w,h):
    cam=unit(cam); ex=unit(np.cross(up,cam))
    tr=np.vstack((ex,-np.cross(cam,ex),cam))
    data=[]
    for s,c in parts:
        if type(s)==np.ndarray:
            hull=trimesh.convex.convex_hull(s)
            tris=hull.triangles
        else:
            v,f=s.tessellate(.005,.045)
            tris=np.array([p.toTuple()for p in v])[f]
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        normals/=np.maximum(1.e-8,np.linalg.norm(normals,axis=1)[:,None])
        shade=.60+.41*np.maximum(0,normals@unit([-.46,-.6,.89]))+.14*abs(normals@cam)
        colors=np.clip(shade[:,None]*np.frombuffer(bytes.fromhex(c),np.uint8)[None,:],0,255).astype(np.uint8)
        data.append((tris@tr.T,colors))
    points=np.concatenate([p for p,c in data]).reshape(-1,3)
    span=np.ptp(points,axis=0);mid=points.min(axis=0)+span*.5
    scale=min((w-15)/span[0],(h-15)/span[1])
    depth=np.full((2*h,2*w),-1.e12)
    pixels=np.full((2*h,2*w,3),255,np.uint8)
    for tris,colors in data:
        draw_faces((tris-mid)*scale*2+[w,h,0],colors,depth,pixels)
    def proj(p):
        return ((np.array(p)@tr.T-mid)*scale)[:2]+[w/2,h/2]
    return Image.fromarray(pixels),proj
def assembly(b):
    p=b.parts()
    a=[]
    for k,s in p.items():
        c='46576B'
        if k=='rotor':
            s=s.rotate((0,0,0),(0,0,1),30)
            c='209A90'
        elif k=='deck':c='C0D4E2'
        elif k=='tray':c='F2AE48'
        elif k.startswith('leg'):c='688CA7'
        elif k in ('lower','upper'):c='9CAFC7'
        a.append((s,c))
    rad=math.radians(30)
    rot=np.array([[math.cos(rad),math.sin(rad),0],[-math.sin(rad),math.cos(rad),0],[0,0,1]])
    for seed,c in zip(seeded(b,'edge'),['FF8A34','FFCA53']):a.append((seed@rot,c))
    return a
def image(outfile):
    b=fixtures[0]
    W,H=1620,1080
    img=Image.new('RGB',(2*W,2*H),'#EAF1F5')
    d=ImageDraw.Draw(img)
    def q(p):return tuple(int(round(i*2))for i in p)
    def label(x,y,t,size=19,col=navy,bold=False,anchor='lm'):
        try:
            f=ImageFont.truetype('Arial Bold.ttf' if bold else 'Arial.ttf',2*size)
        except OSError:
            import matplotlib as mpl
            fallback='DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
            f=ImageFont.truetype(str(Path(mpl.get_data_path())/'fonts'/'ttf'/fallback),round(1.77*size))
        xy=q((x,y))
        bb=d.textbbox(xy,t,font=f,anchor=anchor)
        assert min(bb)>=0 and bb[2]<=img.width and bb[3]<=img.height,(t,bb)
        d.text(xy,t,font=f,fill=col,anchor=anchor)
    def line(p,c=dim,w=2):d.line([q(x)for x in p],fill=c,width=round(w*2))
    def card(x,y,w,h):d.rounded_rectangle(q((x,y,x+w,y+h)),radius=38,fill='white')
    def dot(p,r=5,c=navy):d.ellipse(q((*np.subtract(p,r),*np.add(p,r))),fill=c)
    def lead(p,lx,ly,txt,right=True):
        px=lx-8 if right else lx+8
        mx=px-20 if right else px+20
        line([p,(mx,ly),(px,ly)],navy,1.4);dot(p,4)
        label(lx,ly,txt,18,navy,True,'lm' if right else 'rm')
    label(36,42,'Tilted disc  /  Manual double-load test',39,navy,True)
    label(36,86,'Hand-placed inert blanks    •    55° incline    •    Three pockets, 120° apart    •    Millimetres',22,dim)
    label(1577,46,'BENCH DESIGN     01',19,teal,True,'rm')
    label(1577,83,'CAD checks only',20,dim,False,'rm')
    card(28,126,818,860);card(864,126,728,480);card(864,624,728,362)
    label(54,164,'01    Handwheel and stand',25,navy,True)
    label(54,201,'#2566 shown at inspection with two blanks on edge.',19,dim)
    a=assembly(b)
    upright_parts=[(upright(s) if not isinstance(s,np.ndarray) else np.array([xyz(*r) for r in s]),c)for s,c in a]
    v,project=render(upright_parts,[-.76,-1,.83],[0,0,1],742,622)
    img.paste(v,q((63,251)))
    def m(*p):return project(xyz(*p))+[63,251]
    lead(m(-13,8,28),141,283,'Grip',False)
    lead(m(12,41,16),630,262,'Retaining rim')
    lead(m(-60,-14,-34),110,798,'Stand',False)
    lead(project([7,-1,6])+[63,251],596,865,'Catch tray')
    label(55,916,'120 × 108 footprint    /    111 high    /    Ø83.2 disc in Ø84 wall',21,teal,True)
    label(55,953,'Turn the central grip. Keep fingers away from the rim and outlet.',19,dim)
    label(890,164,'02    Working face',25,navy,True)
    label(890,201,'View normal to the deck. Turn counterclockwise.',19,dim)
    v,project2=render([x for x in a if not x[1] in ('F2AE48','688CA7')],[0,0,1],[0,1,0],425,342)
    img.paste(v,q((880,226)))
    def f(p):return project2(p)+[880,226]
    for r in (17,41.6,42,45):
        line([f((*pt(r,a),0))for a in np.arange(0,360.5,.5)],('#166A67' if r==17 else '#718FA5'),1.1 if r!=41.6 else .5)
    for i in range(3):
        t=30+120*i
        line([f((*pt(r,t),0))for r in [13,18]],'white',1.5)
    for t in [0,30,90]:
        line([f((*pt(r,t),0))for r in [42,45]],navy,2)
    for r in [b.ri-1,42]:
        line([f((*pt(r,t),0))for t in np.linspace(84-b.a,96+b.a,40)],navy,1.4)
    for t in [84-b.a,96+b.a]:
        line([f((*pt(r,t),0))for r in [b.ri-1,42]],navy,1.4)
    label(1088,276,'Window',13,navy,True,'mm')
    ends=[f(b.ray+t*b.axis) for t in (-30,30)]
    line(ends,'white',4)
    for i in range(15):
        line([ends[0]+(ends[1]-ends[0])*t/15 for t in (i,i+.7)],orange,2.5)
    for i,(ang,name,desc) in enumerate([(0,'Load','Right rim'),(30,'Inspect','Beam line'),(90,'Release','Top window')]):
        p=f((*pt(45,ang),16))
        dot(p,5,orange if i==1 else navy)
        y=266+89*i
        label(1313,y,f'{ang}°',23,orange if i==1 else teal,True)
        label(1376,y,name,22,navy,True)
        label(1376,y+29,desc,18,dim)
    label(1312,535,'Stop on a pair.',19,orange,True)
    label(891,575,'Dashed line shows the proposed beam through two Ø1.3 ports.',18,dim)
    label(890,662,'03    Fixed axle and rotating hub',25,navy,True)
    label(890,702,'Section through the axis. Bearing spacing is 20.8.',19,dim)
    # Axial section, left is the back, right is the grip.
    sc=6.15; x0,y0=979,840
    def region(z1,z2,r1,r2,color):
        for k in [-1,1]:
            xy=sorted([y0+r1*k*sc,y0+r2*k*sc])
            d.rectangle(q((x0+z1*sc,xy[0],x0+z2*sc,xy[1])),fill=color)
    region(-3,0,3.25,20,'#B0C8DA');region(-1.30,0,3.25,6.13,'white')
    region(-11,.3,0,3,'#384F61');region(.3,30.3,0,4,'#384F61')
    region(30.30,35.7,0,6.5,'#384F61');region(-9.6,-4.6,3,5,'#56748C')
    region(-4.6,-3,3.2,6,'#AA7440');region(-1.3,.3,3.2,6,'#D57027')
    region(.3,28.1,11.05,17,'#209A90');region(.3,2.4,17,20,'#209A90')
    region(7.3,21.1,9.8,11.05,'#209A90');region(28.3,30.3,4,5.5,'#D57027')
    for z in [.30,21.1]:region(z,z+7,4,11,'#7897B8')
    for i,(col,t) in enumerate([('#384F61','Ø8 × 30 shoulder'),('#7897B8','Two 608 bearings'),('#D57027','Washer and shims'),('#209A90','Ø34 grip')]):
        y=750+43*i;dot((1256,y),7,col);label(1273,y,t,20,navy,True)
    label(1246,933,'0.30 gap   /   0.20 float',19,teal,True)
    label(36,1033,'Use one matching deck and rotor per blank shape. Measure the actual clearances before loading.',22,navy,True)
    img.resize((W,H),Image.Resampling.LANCZOS).save(outfile)
if __name__=='__main__':
    from datetime import datetime
    path=here/('overview_'+datetime.now().strftime('%y%m%d_%H%M')+'.png')
    assert not path.exists()
    image(path)


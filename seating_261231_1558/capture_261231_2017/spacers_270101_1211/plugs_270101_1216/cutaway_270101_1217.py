"""Two matched CAD sections. The nominal blanks illustrate bounding boxes only."""
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from scipy.spatial import ConvexHull
D=Path(__file__).resolve().parent
checks=json.loads((D/'plug_checks_270101_1216.json').read_text())
blocks=json.loads((D.parent/'validation_270101_1213.json').read_text())
stock=json.loads((D.parents[2]/'flow/hardware_261231_1614.json').read_text())['stock_fork']
ink='#143343';muted='#496171';steel='#8da4b1';gray='#e4edf0';gate='#744b98'
teal='#008378';orange='#dd722a';green='#bfe8ce'
W=1520;H=1160
im=Image.new('RGB',(W*2,H*2),'#eef3f4')
d=ImageDraw.Draw(im)
def text(x,y,label,size=17,col=ink,bold=True,anchor='lm'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size*2)
    d.text((2*x,2*y),label,font=f,fill=col,anchor=anchor)
def line(a,b,c=ink,w=1):
    d.line([tuple(2*u for u in p)for p in [a,b]],fill=c,width=round(2*w))
def rect(x,y,w,h,col,r=0):
    d.rounded_rectangle((x*2,y*2,(x+w)*2,(y+h)*2),radius=r*2,fill=col)
def title(x,y,u,name):
    rect(x,y-8,16,16,u,3);text(x+24,y,name,17)
text(36,42,'Shortening the throat and the rotating pocket',36)
text(36,86,'Section at the loading position. The stepped orange part rides inside the drum. The teal stop stays above the sliding forks.',21,muted,False)
for x,c,n in [(36,orange,'Rotating plug'),(251,teal,'Stationary block'),(490,gate,'Forks'),(615,green,'Blank envelope'),(840,steel,'Drum'),(986,'#bccbd1','Housing')]:title(x,129,c,n)
text(1478,129,'All dimensions in mm',17,muted,True,'rm')

class View:
    def __init__(self,xc,yzero,scale):self.xc=xc;self.yzero=yzero;self.scale=scale
    def x(self,u):return self.xc+self.scale*u
    def y(self,v):return self.yzero-self.scale*v
    def poly(self,a,color,edge=ink):
        pts=[(2*self.x(u),2*self.y(v))for u,v in a]
        d.polygon(pts,fill=color,outline=edge,width=2)
    def box(self,a,b,h,k,col,edge=ink):
        self.poly([(a,h),(b,h),(b,k),(a,k)],col,edge)
    def annotate(self,u,v,label,size=16,color=ink):
        text(self.x(u),self.y(v),label,size,color,True,'mm')
    def dim(self,a,b,z,label):
        aa=self.x(a);bb=self.x(b);h=self.y(z)
        line((aa,h),(bb,h))
        for p in (aa,bb):line((p,h-6),(p,h+6))
        text(.5*(aa+bb),h-15,label,15,ink,True,'mm')
    def project(self,v,axes,color):
        q=np.unique(np.array(v)[:,axes],axis=0)
        self.poly(q[ConvexHull(q).vertices],color)
for j,(r,upper) in enumerate(zip(checks,blocks)):
    X=389+742*j
    y=165
    L,B,T=r['nominal_blank_mm'];F=r['shelf_top_mm'];f=r['face_mm']
    assert abs(f-upper['front_y_mm'])<1.e-7
    rect(X-357,y,714,866,'white',12)
    text(X,196,('Round  9 × 3.6'if j==0 else 'Triangle  15 × 7 × 4.4'),24,ink,True,'mm')
    text(X,227,'SIDE CUTAWAY    /    Feed moves to the right',15,muted,True,'mm')
    side=View(X,800,18)
    side.box(-15.2,-12.675,22.6,24,gray)
    side.poly([(-18,23),(-18,24+3.2*5.325/9),(-12.675,24),(-12.675,23)],gray)
    side.box(15.2,18.4,10,30,gray)
    side.box(12.675,16.675,22.6,30,gray)
    side.box(-14.8,14.8,10,12.95,steel)
    side.box(-14.8,-12.375,12.95,22,steel)
    side.box(12.375,14.8,12.95,22,steel)
    side.poly([(-12.20,12.95),(12.375,12.95),(12.375,21.80),(f,21.80),(f,F),(-12.20,F)],orange)
    side.box(f,12.375,25.45,30,teal)
    side.box(-12.,12.,22.85,24.85,'#d6c8df',gate)
    side.annotate(0,23.85,'Fork silhouette',15,gate)
    side.dim(-12.375,f,27.7,f'{L+1.2:.2f} open')
    side.annotate((12.375+f)/2,27.6,'Fixed',16,'white')
    side.annotate((12.375+f)/2,18.6,'Plug',17,ink)
    side.annotate(0,11.43,'Stock drum',16,ink)
    side.box(-11.775,-11.775+L,F,F+T,green)
    side.annotate(-11.775+L*.5,F+T*.5,f'{L:.0f} × {T:.1f}',16)
    side.annotate(-11.775+L*.5,(12.95+F)/2,f'Z {F:.2f}',15)
    line((X-332,646),(X+332,646),'#d0dfe4')
    text(X,673,'FRONT CUTAWAY    /    Through the shelf at the blank',15,muted,True,'mm')
    # A lateral section showing the two individual closed gates with their central gap.
    front=View(X,1233,21.5)
    for obj in stock:
        k=obj['id']
        if k not in [122,123,124,126,127,128,132,133]:continue
        v=np.array(obj['vertices'])
        if k in (132,133):
            v[:,0]+=3.4 if k==132 else -3.4
            v[:,0]=np.clip(v[:,0],-15.,15.)
            front.project(v,[0,2],gate)
        else:
            # Exact cross-section of the convex stock cheek, clipped at the drawing border.
            from scipy.spatial import ConvexHull
            q=np.unique(v[:,[0,2]],axis=0);q=q[ConvexHull(q).vertices]
            s=np.sign(q[0,0]);path=[]
            for a,b in zip(q,np.roll(q,-1,axis=0)):
                if abs(a[0])<=15:path.append(a)
                if (abs(a[0])<15)!=(abs(b[0])<15):
                    path.append(a+(b-a)*(s*15-a[0])/(b[0]-a[0]))
            front.poly(path,steel)
    front.box(-15,15,11.5,12.95,steel)
    front.project(r['shelf_vertices_mm'],[0,2],orange)
    front.box(-B/2,B/2,F,F+T,green)
    front.annotate(0,F+T/2,f'{B:.0f} mm wide',16)
    front.annotate(0,14.97,'Shelf',16)
    front.annotate(-9,23.85,'Left fork',15,'white')
    front.annotate(9,23.85,'Right fork',15,'white')
    front.annotate(0,12.20,'Drum floor',15)
    front.dim(-1.65,1.65,23.05,'3.30 gap')
    text(X,1010,'0.175 inlet gap   ·   0.146 minimum bevel clearance',16,muted,True,'mm')
text(34,1065,'Static mockup only. The plug has no retainer. Do not rotate the drum with an unsecured plug.',22,'#904118')
text(34,1101,'The green rectangle shows nominal dimensions in a centered pose. Forks are projected in the side view. Parts of the housing are omitted.',18,muted,False)
text(34,1133,'The upper hook and saddle sit beyond these sections. Empty-machine clearances do not establish single-tablet performance.',18,muted,False)
im.resize((W,H),Image.Resampling.LANCZOS).save(D/'cutaway_270101_1217.png')

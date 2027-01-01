"""Scaled front views of the pocket feeder modules, plus a plan and drive timeline."""
from families_261231_1232 import *
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from scipy.spatial import ConvexHull
from math import pi,sin,cos
for key,a,b in [('B','Arial Bold','DejaVuSans-Bold'),('R','Arial','DejaVuSans')]:
    f=Path('/System/Library/Fonts/Supplemental')/(a+'.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/(b+'.ttf')
    pdfmetrics.registerFont(TTFont(key,str(f)))
navy='#102F42';slate='#456475';pale='#EFF5F7';light='#CAE0E8';white='#FFFFFF';teal='#006A63';blue='#1A5AA8';amber='#BB5013';sand='#FFCB70';aqua='#9AD8CA';soft='#DFEFEF'
class Drawing:
    def __init__(self,file):
        self.file=file
        self.c=Canvas(str(file),pagesize=(1020,760))
        self.c.setTitle('Staging and refill | Large capsule feeder')
        self.c.setAuthor('Open dispenser project')
    def text(self,x,y,s,size=12,color=navy,bold=False,center=False,limit=972):
        f='B' if bold else 'R';s=str(s)
        assert pdfmetrics.stringWidth(s,f,size)<limit,(s,limit)
        self.c.setFont(f,size);self.c.setFillColor(HexColor(color))
        (self.c.drawCentredString if center else self.c.drawString)(x,760-y,s)
    def para(self,x,y,s,w,n,size=12,color=slate):
        a=simpleSplit(s,'R',size,w)
        assert len(a)<=n,(a,n)
        for i,t in enumerate(a):self.text(x,y+i*size*1.3,t,size,color)
    def box(self,x,y,w,h,col):
        self.c.setFillColor(HexColor(col));self.c.rect(x,760-y-h,w,h,stroke=0,fill=1)
    def path(self,pts,line=navy,fill=None,width=1):
        p=self.c.beginPath();p.moveTo(pts[0][0],760-pts[0][1])
        for x,y in pts[1:]:p.lineTo(x,760-y)
        if fill:p.close();self.c.setFillColor(HexColor(fill))
        self.c.setStrokeColor(HexColor(line));self.c.setLineWidth(width)
        self.c.drawPath(p,stroke=1,fill=int(bool(fill)))
    def arrow(self,x1,y1,x2,y2,c=teal,width=1.4,head=5,both=False):
        self.path([(x1,y1),(x2,y2)],c,None,width)
        for a,b in ([(x1,y1),(x2,y2)],[(x2,y2),(x1,y1)]) if both else [((x1,y1),(x2,y2))]:
            u=np.subtract(b,a);u=u/np.linalg.norm(u);v=np.array([-u[1],u[0]])
            self.path([b,b-u*head+v*head*.52,b-u*head-v*head*.52],c,c,.6)
    def header(self,title,subtitle,page):
        self.box(0,0,1020,6,teal)
        self.text(30,32,'OPEN DISPENSER     /     LARGE CAPSULES     /     NO BOTTLE SHAKER',11,teal,True)
        self.text(868,32,f'SIMULATION    •    {page:02d}',11,slate,True)
        self.text(30,66,title,25,navy,True)
        self.text(30,88,subtitle,13,slate)
    def footer(self,text):
        self.box(30,716,960,1,light);self.text(30,738,text,11,slate)
    def front(self,x,name,title,caption):
        self.box(x,110,306,403,pale)
        self.text(x+15,135,title,16,navy,True,limit=285)
        self.text(x+15,155,caption,11,slate,limit=280)
        cx=x+127
        def pt(u,z):return cx+u*3.16,481-(z-22)*3.16
        def face(pts,stroke=slate,fill=light):self.path([pt(u,z) for u,z in pts],stroke,fill,1)
        parts=shape(name,'H24')
        for sign in [-1,1]:
            for i in [0,1,2]:
                o=next((o for o in parts if o['id']==i),None)
                if o is None:continue
                v=np.array(o['vertices'])[:,[0,2]].copy();v[:,0]*=sign;v[:,1]=np.minimum(v[:,1],121.)
                face(v[ConvexHull(v).vertices])
            face([(u*sign,z) for u,z in [(16,19),(18,19),(18,88),(16,88)]])
            face([(u*sign,z) for u,z in [(16,20),(9.65,20),(9.65,26.95),(16,29.49)]])
            face([(u*sign,z) for u,z in [(1.4,19),(9.45,19),(9.45,27.95),(5.03,27.95),(1.4,24.32)]],teal,aqua)
        for o in parts:
            if o['id']>=130:
                v=np.array(o['vertices'])[:,[0,2]]
                face(v[ConvexHull(v).vertices],amber,sand)
        cfg=STAGES[name];gap=cfg.gap
        u=-16 if cfg.form=='side' else -gap/2
        self.arrow(*pt(u,42),*pt(u+gap,42),amber,1.1,3.5,True)
        self.text(pt(u+gap/2,0)[0],pt(0,37)[1],f'{gap:g} mm',10,amber,True,True)
        self.arrow(*pt(u+gap/2,64),*pt(u+gap/2,51),teal,1.6,5)
        self.arrow(*pt(-14.7,92),*pt(14.7,92),slate,1,4,True)
        self.text(cx,pt(0,94.5)[1],'30 mm',10,navy,True,True)
        for h,t in [(106,'Neck'),(70,'Reserve'),(49,'Shelf'),(26,'Stairs')]:
            self.path([pt(19,h),(x+208,pt(0,h)[1])],slate)
            self.text(x+216,pt(0,h)[1]+3.5,t,11,amber if h==49 else teal if h==26 else navy,True)
    def first(self):
        self.header('A reservoir above the moving V','Front sections looking toward the drum. Gold surfaces carry the pile. Capsules drop through the opening onto the green rails.',1)
        self.front(30,SENSE,'A    Centered V','Two sloping wings  /  short shoulder')
        self.front(357,NARROW,'B    Narrow V and taper','Two sloping wings  /  continuous neck')
        self.front(684,SIDE,'C    Offset shelf','One sloping wing  /  short shoulder')
        self.text(30,540,'One drive, three ways to couple it',18,navy,True)
        self.text(30,562,'All three examples above use the demand option. The alternatives below show how the shelf can move relative to the stairs.',12,slate)
        for j,(title,note) in enumerate([('Continuous','The shelf repeats the rail orbit at 18 Hz. The fixed version holds the same shelf still.'),
                    ('Drum cam','A cam transmits the stair motion briefly on each return, whether or not the stairs are full.'),
                    ('On demand','An ideal sensor engages a clutch for two cycles when at most two centers are on the stairs.')]):
            x=30+327*j
            self.text(x,590,title,14,teal,True)
            self.path([(x,620),(x+299,620)],light)
            a=np.linspace(0,6,450)
            env=np.ones_like(a) if j==0 else .8*np.where(abs(a-2.5)<1.2,.5+.5*np.cos(pi*(a-2.5)/1.2),0) if j==1 else .8*np.where((a>=2)&(a<=4),.5-.5*np.cos(pi*(a-2)),0)
            self.path(list(zip(x+49.8*a,620-16*np.sin(2*pi*a)*env)),amber,None,1.7)
            self.para(x,660,note,299,3,12)
        self.footer('Neutral sections in mm. Waveforms illustrate six rail cycles. Linkages, supports, sensing, and force limits remain unbuilt. Use inert blanks for testing.')
    def finish(self):self.c.save()
if __name__=='__main__':
    t=stamp();path=ROOT/'views'/f'staging_sections_{t}.pdf'
    assert not path.exists()
    d=Drawing(path);d.first();d.finish()
    subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-scale-to','1520','-png',str(path),str(path.with_suffix(''))],check=True)
    print(path)

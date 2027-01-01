"""Dimensioned transverse sections of the feed groove, generated from the study geometry."""
from clearance_261230_1535 import HERE,cases,shape,np,datetime
from math import hypot,sqrt
import subprocess,shutil
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
for k,m,l in [('A','Arial','LiberationSans-Regular'),('B','Arial Bold','LiberationSans-Bold')]:
    f=Path('/System/Library/Fonts/Supplemental')/(m+'.ttf')
    if not f.exists(): f=Path('/usr/share/fonts/truetype/liberation2')/(l+'.ttf')
    pdfmetrics.registerFont(TTFont(k,str(f)))
INK='#102D3D'; TEXT='#244555'; AQUA='#006F67'; SUB='#486576'; GREY='#ABC2CE'
LEFT='#3064B1';RIGHT='#B44E40';BLUE='#DCE9FB';CORAL='#FCE1DC';GOLD='#94600B'
W,H=1120,690
class Paper:
    def __init__(self,path):
        self.c=Canvas(str(path),pagesize=(W,H))
        self.c.setTitle('V groove, mouth, and lower slot')
    def box(self,x,y,w,h,fill):
        self.c.setFillColor(HexColor(fill));self.c.rect(x,y,w,h,stroke=0,fill=1)
    def label(self,x,y,t,size=14,color=TEXT,bold=False,align='center',limit=1050):
        face='B' if bold else 'A'
        length=pdfmetrics.stringWidth(t,face,size)
        assert length<limit,(t,length,limit)
        self.c.setFont(face,size);self.c.setFillColor(HexColor(color))
        {'center':self.c.drawCentredString,'left':self.c.drawString,'right':self.c.drawRightString}[align](x,y,t)
    def path(self,p,color=INK,width=1,fill=None,dash=None):
        c=self.c;c.saveState();c.setStrokeColor(HexColor(color));c.setLineWidth(width)
        if dash:c.setDash(dash)
        g=c.beginPath();g.moveTo(*p[0])
        for v in p[1:]:g.lineTo(*v)
        if fill:g.close();c.setFillColor(HexColor(fill))
        c.drawPath(g,stroke=1,fill=1 if fill else 0)
        c.restoreState()
    def dot(self,x,y,r,fill,edge='white',width=1.5):
        self.c.setStrokeColor(HexColor(edge));self.c.setFillColor(HexColor(fill));self.c.setLineWidth(width)
        self.c.circle(x,y,r,fill=1,stroke=1)
    def dimension(self,x1,x2,y,base=None,color=INK):
        if base is not None:
            for x in (x1,x2):
                dy=1 if y>=base else -1
                self.path([(x,base+dy*3),(x,y+dy*6)],GREY,.85)
        self.path([(x1,y),(x2,y)],color,1.15)
        for x,t in [(x1,1),(x2,-1)]:
            self.path([(x,y),(x+t*7,y+2.6),(x+t*7,y-2.6)],color,.5,color)

from feed_261230_1530 import DATA,BASE
def dims(case,dr='H24'):
    cfg=cases[case];assert cfg.bank==1
    parts=shape(case,dr)
    key='vee' if cfg.shoulder else 'capped_v'
    bodies=[w for w in parts if w['role']==key and w['id']==61]
    v=np.asarray(bodies[0]['vertices'])
    a=v[v[:,1]==v[:,1].min()]
    xs=sorted(set(a[:,0]));inner,rim=xs[:2]
    def height(a,x):return a[a[:,0]==x,2].max()
    dz=height(a,rim)-height(a,inner)
    assert abs(dz-(rim-inner))<1e-7
    if cfg.shoulder:
        b=np.asarray(next(w for w in parts if w['role']=='shoulder' and w['id']==61)['vertices'])
        b=b[b[:,1]==b[:,1].min()]
        wall=height(b,rim)-height(a,rim);outer=b[:,0].max()
    else:
        assert abs(height(a,rim)-height(a,xs[-1]))<1e-7
        wall=0;outer=xs[-1]
    assert abs(cfg.shoulder-wall)<1e-7
    assert abs(2*inner-2.8)<1e-7 and abs(2*rim-(8.56 if dr=='H24' else 7.60)-cfg.margin)<1e-7
    return inner,rim,outer,wall
def render(p):
    for rate in ['vfast','vslow']:
        for wall in ['','wall']:
            for margin in ('3','8','15'):
                for dr in ['H22','H24']:dims(rate+wall+margin,dr)
    r=DATA['configs'][BASE]['size00']['diameter']/2
    assert r==4.28
    p.box(0,0,W,H,'#FFFFFF')
    p.box(0,682,W,8,AQUA)
    p.label(30,653,'BOTTLE-FED DISPENSER     /     TRANSVERSE SECTION',12,AQUA,True,'left')
    p.label(1090,653,'H24     /     SIZE 00     /     MILLIMETERS',12,SUB,True,'right')
    p.label(30,612,'A close-fitting V has two different openings',30,INK,True,'left')
    p.label(30,583,'The mouth spans the upper edges of the V. The slot separates the two moving halves at the bottom.',17,TEXT,False,'left')
    for i,(name,title) in enumerate([('vslow8','A     Flat shoulders'),('vslowwall8','B     Raised shoulders')]):
        a,b,c,h=dims(name)
        assert abs(b-r-.4)<1e-8
        zc=r*sqrt(2)-a
        zrim=b-a
        touch=r/sqrt(2)
        assert a<touch<b and abs(hypot(touch,touch-a-zc)-r)<1e-7
        assert bool(zrim+h>zc)==bool(h)
        cx=285+550*i;cy=207;scale=24
        def x(v):return cx+scale*v
        def z(v):return cy+scale*v
        def pts(xz):return [(x(u),z(v)) for u,v in xz]
        p.box(cx-259,90,518,470,'#F4F8FA')
        p.label(cx-242,529,title,19,INK,True,'left')
        p.label(cx-242,507,'The V ends in a flat ledge.' if not h else 'A 2.40 mm wall rises from each edge.',14,TEXT,False,'left')
        p.path(pts([(0,-1.70),(0,9.10)]),GREY,.8,dash=[4,3])
        for s,fill,edge in [(-1,BLUE,LEFT),(1,CORAL,RIGHT)]:
            vv=[(s*a,-1.7),(s*a,0),(s*b,zrim)]
            if h:vv.append((s*b,zrim+h))
            vv.extend([(s*c,zrim+h),(s*c,-1.7)])
            p.path(pts(vv),edge,1.8,fill)
            p.path(pts([(s*a,0),(0,-a)]),edge,.85,dash=[2,3])
            # The aligned pair moves vertically by +/- 1.6 mm. Show only the outer ledges.
            for d in (-1,1):
                p.path(pts([(s*7.7,zrim+h+d*1.6),(s*c,zrim+h+d*1.6)]),edge,1.3,dash=[4,3])
            xx=x(s*8.65);bottom=z(zrim+h-1.6);top=z(zrim+h+1.6)
            p.path([(xx,bottom),(xx,top)],edge,1.3)
            for zz,d in [(bottom,1),(top,-1)]:
                p.path([(xx-3.6,zz+7*d),(xx,zz),(xx+3.6,zz+7*d)],edge,1.4)
            p.label(x(s*5.8),183,'LEFT HALF' if s<0 else 'RIGHT HALF',10.5,edge,True)
        p.dot(cx,z(zc),r*scale,'#FFF0CB',GOLD,1.8)
        p.label(cx,z(zc)+23,'SIZE 00',11,GOLD,True)
        p.label(cx,z(zc)+3,'Ø 8.56 mm',17,INK,True)
        p.dimension(x(-r),x(r),z(zc)-4,None,GOLD)
        p.label(cx,z(zc)-31,'90° V',14,INK,True)
        for s in [-1,1]:
            p.dot(x(s*touch),z(touch-a),4.7,AQUA,'#FFFFFF',1.1)
        p.dimension(x(-b),x(b),460,z(zrim+h),AQUA)
        p.label(cx,471,'9.36 mm mouth',17,AQUA,True)
        p.dimension(x(-a),x(a),138,z(-1.7),INK)
        p.label(cx,111,'2.80 mm slot',16,INK,True)
        if h:
            y=z(zc)
            p.path([(x(r),y),(x(b),y)],AQUA,2.4)
            p.path([(x((b+r)*.5),y),(x(5.6),z(6.70)),(x(6.6),z(6.70))],AQUA,1.2)
            p.label(x(7.0),z(8.30),'0.40 mm',15,AQUA,True)
            p.label(x(7.0),z(7.60),'per side',12,AQUA)
        else:
            anchor=x(-touch),z(touch-a)
            p.path([anchor,(x(-5.0),z(2.80)),(x(-6.55),z(5.10))],AQUA,1.1)
            p.label(x(-6.55),z(6.1),'Contact',13,AQUA,True)
            p.label(x(-6.55),z(5.42),'point',13,AQUA,True)
    p.label(30,60,'The centered capsule touches both slopes. The level section shows a single pair of aligned teeth with no load or deflection.',14,TEXT,False,'left')
    p.label(30,34,'Dashed ledges mark ±1.60 mm of vertical travel in the slow case. The fast case staggers the teeth and moves each half ±2.70 mm.',14,SUB,False,'left')
if __name__=='__main__':
    path=HERE/datetime.now().strftime('vee_mouth_%y%m%d_%H%M.pdf')
    if path.exists():raise FileExistsError(path)
    doc=Paper(path);render(doc);doc.c.save()
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm','-scale-to','2240','-singlefile','-png',str(path),str(path.with_suffix(''))],check=True)
    print(path)

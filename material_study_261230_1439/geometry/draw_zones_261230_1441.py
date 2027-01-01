"""Draw dimensioned material assignments from verified geometry. Run with Python and ReportLab."""
import json, math, subprocess, sys, shutil
from pathlib import Path
from datetime import datetime
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import HexColor
from math import sin,cos,sqrt,hypot,radians
root=Path(__file__).resolve().parent
d=json.loads((root/'section_inputs_261230_1441.json').read_text())
item=d['H24']
for ref,face,linux in [('A','Arial','LiberationSans-Regular'),('B','Arial Bold','LiberationSans-Bold')]:
    f=Path('/System/Library/Fonts/Supplemental')/(face+'.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/liberation2')/(linux+'.ttf')
    pdfmetrics.registerFont(TTFont(ref,str(f)))
W,H=1188,826
ink='#133447';sub='#435D6D';white='#FFFFFF';blank='#F3F7F8';base='#DBE5E9';edge='#9CB1BC'
drum='#BCD4D7';gauge='#FFEDBB';outline='#96662B'
colors=['', '#00786D','#C0411A','#534298','#A02F66','#245FAC','#976000','#8C379A','#11445C']
dest=root/datetime.now().strftime('contact_zones_%y%m%d_%H%M.pdf')
if dest.exists():raise FileExistsError(dest)
class Sheet:
    def __init__(self):
        self.p=Canvas(str(dest),pagesize=(W,H))
        self.p.setTitle('G140-L04 capsule contact zones')
        self.p.setAuthor('Open dispenser study')
    def text(self,x,y,s,size=12,c=ink,f='B',align=0,width=1000):
        assert pdfmetrics.stringWidth(s,f,size)<width,(s,width)
        p=self.p;p.setFillColor(HexColor(c));p.setFont(f,size)
        [p.drawString,p.drawCentredString,p.drawRightString][align](x,H-y,s)
    def rect(self,x,y,w,h,c):
        self.p.setFillColor(HexColor(c));self.p.rect(x,H-y-h,w,h,stroke=0,fill=1)
    def path(self,points,line=ink,width=1,fill=None):
        p=self.p;p.setLineWidth(width);p.setLineJoin(1)
        p.setStrokeColor(HexColor(line))
        if fill:p.setFillColor(HexColor(fill))
        e=p.beginPath();e.moveTo(points[0][0],H-points[0][1])
        for x,y in points[1:]:e.lineTo(x,H-y)
        if fill:e.close()
        p.drawPath(e,stroke=int(bool(width)),fill=int(bool(fill)))
    def line(self,*points,c=ink,w=1):
        self.path(points,c,w)
    def tag(self,n,x,y,*to,r=12):
        p=self.p;c=colors[n]
        if to:self.line((x,y),*to,c=c,w=1.7)
        p.setStrokeColor(HexColor(white));p.setLineWidth(1.3);p.setFillColor(HexColor(c))
        p.circle(x,H-y,r,stroke=1,fill=1)
        self.text(x,y+4.4,str(n),13,white,'B',1)
    def arrow(self,a,b,c=ink,double=False,l=6,width=1):
        self.line(a,b,c=c,w=width)
        u,v=(b[0]-a[0]),(b[1]-a[1]);m=hypot(u,v);u=u*l/m;v=v*l/m
        for x,y,z in [(b[0],b[1],1)]+([(a[0],a[1],-1)] if double else []):
            self.path([(x,y),(x-z*u+.38*v,y-z*v-.38*u),(x-z*u-.38*v,y-z*v+.38*u)],c,.4,c)
    def cap(self,x,y,L,R,ang=0):
        p=self.p;p.saveState()
        p.translate(x,H-y);p.rotate(ang);p.setFillColor(HexColor(gauge));p.setStrokeColor(HexColor(outline));p.setLineWidth(1.2)
        p.roundRect(-L/2,-R,L,R,R,fill=1,stroke=1);p.restoreState()
    def header(self):
        self.rect(0,0,W,79,ink)
        self.text(28,35,'Capsule contact zones',27,white)
        self.text(28,59,'G140-L04   /   H24 cassette   /   Ø44 drum at loading   /   Nominal dimensions in millimeters',13,white,'A')
        self.text(1161,35,'MATERIAL STUDY     /     30 DEC 2026',12,'#A2E7DF','B',2)
        self.text(1161,59,'Colored lines locate the tested surfaces. Their widths are symbolic.',13,white,'A',2)
        self.rect(0,79,W,4,colors[1])
        for x,y,w,h,a,b in [(27,128,599,456,'A    Along the drum shaft','Y–Z section'),
                          (644,128,517,199,'B    Exit groove at the lip','X–Z section'),
                          (644,372,517,212,'C    Pocket at midspan','X–Z section')]:
            self.text(x,y-14,a,16);self.text(x+w,y-14,b,12,sub,'A',2)
            self.rect(x,y,w,h,blank)
    def along(self):
        c=item;s=5.1
        def at(y,z):return (452+y*s,615-z*s)
        def rect(a,b,low,high,fill=base):self.path([at(a,low),at(b,low),at(b,high),at(a,high)],edge,.65,fill)
        def polygon(points,fill=base):self.path([at(*p) for p in points],edge,.65,fill)
        def mark(n,*points):self.line(*[at(*q)for q in points],c=colors[n],w=4)
        lip=-c['lane']/2;toe=lip-c['toe_len'];rear=c['rear']
        def bottom(y):
            return c['lip_z']+c['toe_grade']*min(lip-y,c['toe_len'])+c['grade']*max(toe-y,0)
        span=c['span']/2;seat=c['seat']
        rect(-77.2,rear,22,88);rect(-75.9,-69.9,88,92);rect(-46.1,-40.1,88,92)
        rect(-42.8,-lip,88,92);rect(-lip,4-lip,22.6,88)
        rect(15.2,19.2,6.1,52);rect(-19.2,-15.2,6.1,24);rect(-15.2,lip,22.6,24)
        polygon([(rear,23),(rear,bottom(rear)),(toe,bottom(toe)),(lip,24),(lip,23)])
        cover=[(-40,bottom(-40)+24),(-30,bottom(-30)+c['gap_z']),(toe,bottom(toe)+c['gap_z']),(lip,24+c['gap_z'])]
        polygon([(-40,88),*cover,(lip,88)])
        polygon([(-14.8,6.1),(-14.8,22),(-span,22),(-span,seat),(span,seat),(span,22),(14.8,22),(14.8,6.1)],drum)
        mark(1,(rear,bottom(rear)),(toe,bottom(toe)))
        mark(2,(toe,bottom(toe)),(lip,24),(lip,22.6))
        mark(3,(-40,88),*cover,(lip,88))
        mark(4,(-lip,88),(-lip,22.6))
        mark(6,(-span,seat),(span,seat))
        for sign in [-1,1]:
            mark(7,(sign*span,seat),(sign*span,22))
            mark(8,(sign*span,22),(sign*14.8,22))
        for k in (3,4):
            _,__,a,b,z0,z1=d['step_bounds_mm'][k]
            xx,yy=at((a+b)/2,(z0+z1)/2)
            self.cap(xx,yy,s*c['length'],s*c['diameter']/2,0 if k==3 else -c['entry_grade_deg'])
        self.text(452,532,'Size 00',11,outline,'B',1)
        self.text(156,196,'Bottle inlet',13,ink,'B',1)
        self.arrow((156,207),(156,267),colors[1],False,9,2)
        self.tag(1,147,452,at(-57,bottom(-57)))
        self.text(166,457,'27.5°',13,colors[1])
        self.tag(2,281,529,(321,529),at(-17.6,bottom(-17.6)))
        self.text(247,532,'12.4°',12,colors[2],'B',2)
        self.tag(3,305,308,at(-29,bottom(-29)+c['gap_z']))
        self.tag(4,583,291,at(-lip,88-24.4))
        self.tag(7,581,531,at(span,16))
        self.text(454,240,'Drop path',12,sub,'B',1);self.arrow((454,252),(454,330),sub,False,8,1.6)
        x1,y1=at(toe,bottom(toe));x2,y2=at(lip,24)
        self.line((x1,y1+5),(x1,559),c=colors[2]);self.line((x2+1,y2+4),(x2+1,559),c=colors[2])
        self.arrow((x1,554),(x2,554),colors[2],True)
        self.text(332,558,'9.00 run',12,colors[2],'B',2)
        self.text(452,454,'2.00 above',12,colors[2],'B',1)
        self.text(452,467,'drum crown',12,colors[2],'B',1)
        self.line((x2+3,y2),(429,y2),c=colors[2]);self.line((x2+3,y2+10.2),(429,y2+10.2),c=colors[2])
        self.arrow((421,y2-16),(421,y2),colors[2],False,5)
        self.line((421,y2),(421,y2+10.2),c=colors[2])
        self.text(452,572,'24.75 pocket span',11,ink,'B',1)
    def groove(self):
        c=item;gap=c['gap_z'];s=8.1
        def at(x,z):return (902+x*s,281-z*s)
        peak=c['flat_half']+gap/c['bank']
        def polygon(points):self.path([at(*p) for p in points],edge,.65,base)
        def mark(n,*points):self.line(*[at(*q) for q in points],c=colors[n],w=4)
        polygon([(-16,gap),(-16,17.9),(16,17.9),(16,gap)])
        polygon([(-16,gap),(-peak,gap),(-1.8,0),(1.8,0),(peak,gap),(16,gap),(16,-1.8),(-16,-1.8)])
        mark(2,(-peak,gap),(-1.8,0),(1.8,0),(peak,gap))
        mark(3,(-peak,gap),(peak,gap))
        self.tag(3,902,149,at(0,gap));self.tag(2,726,241,(778,241),at(-8,7.44))
        self.text(739,265,'50.2° bank',12,colors[2],'B',1)
        self.arrow((902,167),(902,279),sub,True)
        self.text(912,224,'14.23',12,ink)
        self.line((887.42,285),(887.42,310),c=sub);self.line((916.58,285),(916.58,310),c=sub)
        self.arrow((887.42,304),(916.58,304),sub,True,5)
        self.text(932,309,'3.60 flat',12)
        self.text(1050,197,'Fixed',12,sub)
        self.text(1050,212,'cover',12,sub)
        self.line((1044,200),(1025,200),(1017,156),c=sub)
    def rotor(self):
        c=item;s=15.75
        def at(x,z):return (902+x*s,761-z*s)
        r=c['right'][0][0];t=c['mouth']/2
        fy=c['mouth_z'];w=c['floor_flat']/2;seat=c['seat']
        flank=c['flanks'][1][:-1]+[[t,fy]]
        def arc(r,a,b,n=40):return [(a+(b-a)*i/n,sqrt(r*r-(a+(b-a)*i/n)**2)) for i in range(n+1)]
        def polygon(points,bg):self.path([at(*p)for p in points],edge,.65,bg)
        def mark(n,points):self.line(*[at(*q)for q in points],c=colors[n],w=4)
        for u in [-1,1]:
            bore=arc(22.5,u*r,u*14.9)
            polygon([*bore,(u*14.9,24.65),(u*r,24.65)],base)
            mark(5,[(u*r,24.65),bore[0]])
            outer=arc(22,u*t,u*14.9)
            inside=[(u*x,z)for x,z in flank]
            polygon([*inside,*outer[1:],(u*14.9,11.35),(0,11.35),(0,seat)],drum)
            mark(7,inside);mark(8,outer)
        mark(6,[(-w,seat),(w,seat)])
        self.cap(*at(0,seat+4.28),s*8.56,s*4.28)
        self.text(902,482,'Ø8.56',12,outline,'B',1)
        self.text(902,497,'capsule',11,outline,'A',1)
        self.tag(5,750,398,at(-r,23.2))
        self.tag(8,730,529,at(-9.5,sqrt(484-9.5**2)))
        self.tag(7,1074,500,at(4.8,16.55))
        self.tag(6,803,565,(846,565),at(-2.3,seat))
        self.text(902,565,'6.71 flat',11,colors[6],'B',1)
        self.arrow(at(-r+.18,22.95),at(r-.18,22.95),ink,True)
        self.text(902,392,'9.75 throat',12,ink,'B',1)
        self.text(1070,400,'11.47 opening',12,ink,'B',1)
        self.line((1070,406),(1070,416),at(t,fy),c=ink)
    def key(self):
        self.rect(27,600,1134,146,'#EDF3F5')
        labels=[('Ramp','Main bed and both banks'),('Exit lip','Last 9 mm of bed, banks, and lip'),('Cover','Sloped ceiling over the ramp and lip'),('Far stop','Fixed wall opposite the lip'),
          ('Throat sides','Side guides, flares, and lands'),('Pocket floor','Flat central seat only'),('Pocket sides','Chamfers, flares, walls, and inner ends'),('Outer drum','Circumference, rim, and outer ends')]
        for i,(title,desc) in enumerate(labels):
            x=50+(i%4)*279;y=628+(i//4)*65
            self.tag(i+1,x,y)
            self.text(x+22,y+4,title,14,colors[i+1]);self.text(x+22,y+24,desc,11.7,sub,'A',width=243)
        self.text(28,772,'Only the colored contact properties vary. The modeled surface stays in place. No insert thickness or recess is specified.',13)
        self.text(28,796,'Bottle, rails, and housing stay unchanged. The capsule positions are illustrative. H22 uses the same zones with smaller pocket and guide dimensions.',12,sub,'A')
    def draw(self):
        self.header();self.along();self.groove();self.rotor();self.key();self.p.save()
        if shutil.which('pdftoppm'):subprocess.run(['pdftoppm','-singlefile','-scale-to','2150','-png',str(dest),str(dest.with_suffix(''))],check=True)
        print(dest)
if __name__=='__main__':Sheet().draw()

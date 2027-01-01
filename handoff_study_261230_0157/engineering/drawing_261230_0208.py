"""True-scale cross sections from the JSON dimensions produced by measure_261230_0205.py."""
import argparse, math, json, subprocess, shutil
from pathlib import Path
from datetime import datetime
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parent
navy='#12364A'
ink='#1C4052'
muted='#436477'
teal='#006E65'
rotor='#118D81'
walls='#BBD1DA'
edge='#537B8D'
pale='#F2F6F7'
white='#FFFFFF'
gold='#EBA637'
bronze='#9E570A'
for code,mac,linux in [('A','Arial','DejaVuSans'),('B','Arial Bold','DejaVuSans-Bold')]:
    path=Path('/System/Library/Fonts/Supplemental')/(mac+'.ttf')
    if not path.exists():path=Path('/usr/share/fonts/truetype/dejavu')/(linux+'.ttf')
    pdfmetrics.registerFont(TTFont(code,str(path)))

class Diagram:
    W,H=2040,1440
    def __init__(self,dest):
        self.dest=dest
        self.pdf=Canvas(str(dest),pagesize=(self.W,self.H))
        self.pdf.setTitle('Fixed chute and rotating cradle')
        self.pdf.setAuthor('Open vitamin dispenser study')
    def text(self,x,y,s,sz=22,bold=False,c=navy,anchor='left',bound=1700):
        font='B' if bold else 'A'
        width=pdfmetrics.stringWidth(s,font,sz)
        if width>bound:raise ValueError((s,width,bound))
        if anchor=='center':x-=width*.5
        if anchor=='right':x-=width
        if x<0 or x+width>self.W:raise ValueError(s)
        self.pdf.setFont(font,sz)
        self.pdf.setFillColor(HexColor(c))
        self.pdf.drawString(x,self.H-y,s)
    def box(self,x,y,w,h,col):
        self.pdf.setFillColor(HexColor(col))
        self.pdf.rect(x,self.H-y-h,w,h,fill=1,stroke=0)
    def poly(self,pts,col=None,line=None,weight=1.8):
        path=self.pdf.beginPath()
        for i,(x,y) in enumerate(pts):
            (path.moveTo if i==0 else path.lineTo)(x,self.H-y)
        if col:
            path.close()
            self.pdf.setFillColor(HexColor(col))
        if line:
            self.pdf.setLineWidth(weight)
            self.pdf.setLineJoin(1)
            self.pdf.setStrokeColor(HexColor(line))
        self.pdf.drawPath(path,fill=int(bool(col)),stroke=int(bool(line)))
    def save(self):
        self.pdf.showPage()
        self.pdf.save()
        if shutil.which('pdftoppm'):
            subprocess.run(['pdftoppm','-png','-singlefile','-scale-to','2550',str(self.dest),str(self.dest.with_suffix(''))],check=True)
        print(self.dest)

def arc(radius,a,b,n=72):
    return [(radius*math.cos(a+(b-a)*j/n),radius*math.sin(a+(b-a)*j/n)) for j in range(n+1)]

def clipped(points):
    # Replace the uppermost point on each flared wall with its exact 22 mm radius intersection.
    coords=[tuple(p) for p in points]
    if coords[0][0]>coords[-1][0]:coords.reverse()
    for i,adj in [(0,1),(-1,-2)]:
        u,v=coords[i]
        x,y=coords[adj]
        dx,dy=u-x,v-y
        a,b,c=dx*dx+dy*dy,2*(dx*x+dy*y),x*x+y*y-22**2
        t=(-b+math.sqrt(b*b-4*a*c))/(2*a)
        assert -.00001<=t<=1.00001
        coords[i]=(x+t*dx,y+t*dy)
    assert all(math.hypot(x,z)<22.0001 for x,z in coords)
    return coords

class Section:
    def __init__(self,d,x,y,w,h,zmax,scale):
        self.d=d
        self.x=x
        self.y=y
        self.w=w
        self.h=h
        self.scale=scale
        self.zmax=zmax
        self.pdf=d.pdf
        self.pdf.saveState()
        path=self.pdf.beginPath()
        path.rect(x-w/2,d.H-y-h,w,h)
        self.pdf.clipPath(path,stroke=0,fill=0)
    def draw(self,pts,col,line=None,weight=1.8):
        trans=[(self.x+u*self.scale,self.y+(self.zmax-v)*self.scale) for u,v in pts]
        self.d.poly(trans,col,line,weight)
    def end(self):self.pdf.restoreState()
    def walls(self,c):
        for s,key in [(-1,'left'),(1,'right')]:
            raw=c[key]
            x=raw[0][0]
            a=math.acos(abs(x)/22.5)
            base=[(s*u,v) for u,v in arc(22.5,-math.acos(7/22.5),a)]
            curve=[*base,*raw[1:]]
            self.draw([*curve,(s*31,52),(s*31,-31),(s*7,-31)],walls)
            self.draw(curve,None,edge,2.0)

    def drum(self,c):
        cut=clipped(c['cut'])
        a=math.atan2(cut[-1][1],cut[-1][0])
        b=math.atan2(cut[0][1],cut[0][0])
        self.draw([*cut,*arc(22,a,b-2*math.pi,260)],rotor,teal)
    def pt(self,x,z):
        return self.x+x*self.scale,self.y+(self.zmax-z)*self.scale
    def disc(self,x,z,r,col=gold,outline=bronze):
        self.draw([(x+u,z+v) for u,v in arc(r,0,math.tau,100)],col,outline,1.6)
    def capsule(self,a,b,r,col=gold,outline=bronze,weight=2):
        x,z=a
        u,v=b
        k=math.atan2(v-z,u-x)
        pts=[(x+i,z+j) for i,j in arc(r,k+math.pi/2,k+1.5*math.pi,50)]
        pts.extend([(u+i,v+j) for i,j in arc(r,k-math.pi/2,k+math.pi/2,50)])
        self.draw(pts,col,outline,weight)
    def arrow(self,a,b,col=navy,w=3,tip=12):
        x,y=self.pt(*a)
        u,v=self.pt(*b)
        dist=math.hypot(u-x,v-y)
        ux,uy=(u-x)/dist,(v-y)/dist
        length=min(tip,dist*.46)
        self.d.poly([(x,y),(u-ux*length*.6,v-uy*length*.6)],None,col,w)
        self.d.poly([(u,v),(u-length*(ux+uy*.5),v-length*(uy-ux*.5)),(u-length*(ux-uy*.5),v-length*(uy+ux*.5))],col)
    def label(self,x,z,s,size=20,c=navy,bold=True):
        u,v=self.pt(x,z)
        self.d.text(u,v+size*.3,s,size,bold,c,'center')
    def dash(self,on=True):
        if on:self.pdf.setDash(5,4)
        else:self.pdf.setDash()
    def frame(self):
        self.d.box(self.x-self.w/2,self.y,self.w,self.h,pale)

orange='#DE5529'
rust='#A83613'
lite='#F9D1BB'
pill='#FFE199'

violet='#536396'
cover='#BDCAE6'
fin='#EC9876'
ink2='#14394A'
light='#F4F8F9'

def num(x,n=2):
    return f'{x:.{n}f}'.rstrip('0').rstrip('.')

def section_title(d,x,y,n,title,detail,right):
    d.box(x,y-27,38,35,teal)
    d.text(x+19,y,n,23,True,white,'center')
    d.text(x+52,y,title,26,True)
    d.text(right,y,detail,21,False,muted,'right')

class View(Section):
    def __init__(self,d,x,y,w,h,scale,cx,zmax):
        super().__init__(d,x+w/2,y,w,h,zmax,scale)
        self.frame()
        self.x=cx
    def rect(self,x0,x1,y0,y1,col=walls,outline=edge):
        self.draw([(x0,y0),(x0,y1),(x1,y1),(x1,y0)],col,outline)
    def dimension(self,a,b,sz=2.1,c=navy):
        m=tuple((v+u)/2 for v,u in zip(a,b))
        self.arrow(m,a,c,sz,10)
        self.arrow(m,b,c,sz,10)
    def leader(self,tip,corner,end,label,align='left',c=navy):
        self.arrow(corner,tip,c,1.9,9)
        self.draw([corner,end],None,c,1.9)
        u,v=self.pt(*end)
        self.d.text(u,v-7,label,20,True,c,align)
    def witness(self,p,q,c=muted):
        self.draw([p,q],None,c,1.4)

class Sheet:
    def __init__(self,data,dest):
        self.d=Diagram(dest)
        self.data=data
        self.c=c=data['H24']['config']
        self.g=data['H24']['dimensions']
        self.h=c['lane']/2
        self.lip=c['lip_z']
        self.tip=-self.h-c['toe_len']
        self.roof=c['roof_path']
        self.t=c['right'][0][0]
        self.d.pdf.setTitle(c['name']+' | Covered chute and cradle')
    def floor(self,y):
        c=self.c
        delta=-y-self.h
        return self.lip+c['grade']*max(0,delta-c['toe_len'])+c['toe_grade']*min(delta,c['toe_len'])
    def roof_shape(self):
        pts=[]
        for (y0,k),(y1,m) in zip(self.roof,self.roof[1:]):
            for y in ([y0,self.tip] if y0<self.tip<y1 else [y0]):
                pts.append((y,self.floor(y)+k+(m-k)*(y-y0)/(y1-y0)))
        if self.roof:pts.append((-self.h,self.lip+self.c['gap_z']))
        return pts
    def long_view(self):
        d,c,g,h=self.d,self.c,self.g,self.h
        section_title(d,36,164,'A','Longitudinal section','Y–Z   /   Through shaft center',1025)
        s=View(d,36,187,990,663,7.75,762,94)
        # Actual central section of the chute, across the complete approach.
        s.rect(-77.2,-73.2,20,88)
        s.rect(-42.8,h,88,92)
        s.rect(-75.9,-69.9,88,92)
        s.rect(-46.1,-40.1,88,92)
        s.rect(-74,-72,92,102)
        s.rect(-44,-42,92,102)
        s.rect(h,h+4,22.6,88)
        s.rect(15.2,19.2,-31,52)
        s.rect(-19.2,-15.2,-31,self.lip)
        s.rect(-15.2,-h,22.6,self.lip)
        s.draw([(-73.2,23),(-73.2,self.floor(-73.2)),(self.tip,self.floor(self.tip)),(-h,self.lip),(-h,23)],walls,edge)
        if self.roof:
            rs=self.roof_shape()
            s.draw([*rs,(-h,88),(rs[0][0],88)],cover,violet)
        # The X=0 cut exposes the slot and both end rings.
        b=c['span']/2
        s.draw([(-14.8,-22),(-14.8,22),(-b,22),(-b,c['seat']),(b,c['seat']),(b,22),(14.8,22),(14.8,-22)],rotor,teal)
        a=(c['length']-c['diameter'])/2
        z=c['seat']+c['diameter']/2
        s.capsule((-a,z),(a,z),c['diameter']/2,pill,bronze)
        s.label(0,z,'Size 00',18,bronze)
        s.label(-58,84,'Bottle opening',19)
        s.arrow((-58,81),(-58,74),teal,3,12)
        # Actual slope and lip. Dimensions use horizontal run and vertical height.
        s.label(-54,31,f"Approach   {g['entry_grade_deg']:.1f}°",22)
        s.arrow((-61,34),(-61,self.floor(-61)-1),navy,2.2)
        if self.roof:
            y0,k=self.roof[0]
            s.label((y0-h)/2,81,'Fixed cover',22,violet)
            s.label((y0-h)/2,75.5,f"{num(-h-y0,3)} run",21,violet)
            s.dimension((y0,71),(-h,71),2,violet)
            s.dimension((y0-.7,self.floor(y0)),(y0-.7,self.floor(y0)+k))
            s.label(y0-4.3,self.floor(y0)+k/2,num(k),19)
            g0=c['gap_z']
            s.dimension((-h+.6,self.lip),(-h+.6,self.lip+g0))
            s.label(-5.4,self.lip+g0/2,num(g0),20)
        if c['toe_len']:
            s.draw([(self.tip,self.floor(self.tip)),(-h,self.lip)],None,rust,4.4)
            s.leader(((self.tip-h)/2,self.floor((self.tip-h)/2)),(-30,19),(-63,19),f"Toe   {num(c['toe_len'])} run   /   {g['toe_deg']:.1f}°",'left',rust)
        s.witness((h,22),(29,22))
        s.witness((h,self.lip),(29,self.lip))
        s.dimension((22,22),(22,self.lip))
        s.label(27,(22+self.lip)/2,num(self.lip-22),18)
        s.label(24,self.lip+3.5,'Lip rise',18,muted)
        s.dimension((-h,58),(h,58))
        s.label(0,62,f"{num(c['lane'])} gap",21)
        s.arrow((0,53),(0,self.lip+3.8),teal,3.8,14)
        s.end()
    def cross_view(self):
        c,g,h,d=self.c,self.g,self.h,self.d
        section_title(d,1061,164,'B','Exit section','X–Z   /   Just before the lip',2004)
        s=View(d,1061,187,943,296,12.7,1533,19.4)
        j=c['flat_half']
        m=c['bank']
        a=g['lip_fin_half_span']
        top=c['gap_z'] if self.roof else 22.
        wallheight=m*(16-j)
        s.draw([(-16,-6),(-16,wallheight),(-j,0),(j,0),(16,wallheight),(16,-6)],walls,edge)
        for sign in (-1,1):
            s.rect(sign*16,sign*20,-5,26)
            if c['fence']:s.rect(sign*a,sign*16,-5,26,fin,rust)
        if self.roof:s.rect(-16,16,top,25,cover,violet)
        s.dimension((0,0),(0,top))
        s.label(3.15,top*.57,num(top),20)
        s.leader((j,0),(16,-1.9),(28,-1.9),f"{num(2*j)} flat",'right')
        s.leader((-min(4,a-.4),max(0,m*(min(4,a-.4)-j))),(-21,4),(-34,4),f"{g['bank_deg']:.1f}° bank")
        if c['fence']:
            s.leader((a+1.5,10),(21,13),(33,13),'Fixed fin','right',rust)
        else:
            s.leader((g['exit_side_width_mm']/2-.3,top-.25),(21,10),(34,10),'Roof joint','right',violet)
        s.end()
    def pocket(self):
        c,g,h,d=self.c,self.g,self.h,self.d
        section_title(d,1061,540,'C','Pocket section','X–Z   /   Looking along the shaft',2004)
        s=View(d,1061,565,943,285,14.1,1533,30.15)
        s.walls(c)
        s.drum(c)
        r=c['diameter']/2
        s.disc(0,c['seat']+r,r,pill,bronze)
        s.label(0,c['seat']+r,'Ø 8.56',19,bronze)
        s.dimension((-self.t,26),(self.t,26))
        s.label(0,28,num(2*self.t),20)
        s.leader((g['mouth']/2,g['mouth_z']), (14,26),(29,26),f"{num(g['mouth'])} opening",'right')
        s.leader((c['r'],c['flanks'][1][-2][1]),(12,19.2),(29,19.2),f"Flare at Z {num(c['flanks'][1][-2][1],3)}",'right')
        s.leader((-c['r']+.6,c['seat']+.8),(-14,15),(-29,15),f"{num(c['r']-g['floor_flat']/2,3)} × 45°",c='#092F45')
        s.leader((-self.t,22.1),(-14,26),(-29,26),'Bore Ø 45')
        s.label(0,11.4,f"{num(g['floor_flat'])} flat",19,white)
        s.end()
    def plan(self):
        c,g,h,d=self.c,self.g,self.h,self.d
        section_title(d,36,908,'D','Transition to pocket','Plan   /   Cover removed',1025)
        s=View(d,36,930,990,341,8.55,764,20)
        s.rect(-73.2,-h,-16,16,'#E3ECEE',edge)
        f=c['flat_half']
        s.rect(-73.2,-h,-f,f,white,edge)
        for k in (-1,1):
            s.rect(-73.2,h,16*k,20*k)
            s.rect(-h,h,k*self.t,k*16)
            if c['fence']:
                a=g['lip_fin_half_span']
                b=-h-c['fence']
                s.draw([(b,k*16),(b,k*(a+5)),(-h,k*a),(-h,k*16)],fin,rust)
        s.rect(h,h+4,-20,20)
        s.rect(-h,h,-self.t,self.t,rotor,teal)
        s.rect(-c['span']/2,c['span']/2,-self.t,self.t,'#54BAAB',teal)
        u=(c['length']-c['diameter'])/2
        s.capsule((-u,0),(u,0),c['diameter']/2,pill,bronze)
        s.label(0,0,'23.4 × 8.56',19,bronze)
        s.draw([(-h,-16),(-h,16)],None,rust,3.1)
        s.label(-h+3,11,'Lip',18,rust)
        s.dimension((-73.2,11),(-h,11))
        s.label((-73.2-h)/2,13.9,f"{num(73.2-h,3)} horizontal run",20)
        s.arrow((-66,0),(-34,0),teal,4,14)
        s.label(-49,-4,'Feed direction',20,teal)
        if self.c['toe_len']:s.label(self.tip-8,6,'Toe start',18,rust)
        if c['toe_len']:
            s.dash()
            s.draw([(self.tip,-16),(self.tip,9)],None,rust,2.1)
            s.dash(False)
        if c['fence']:
            s.leader((-h-c['fence']/2,-12),(-33,-14),(-62,-14),f"{c['fence']} fin length",'left',rust)
        else:s.label(-41,-12,'No side fins',20,muted)
        s.dimension((-c['span']/2,-11),(c['span']/2,-11))
        s.label(0,-8.2,f"{num(c['span'])} pocket",20)
        s.end()
    def table(self):
        d=self.d
        section_title(d,1061,908,'E','Size comparison','Nominal dimensions in mm',2004)
        cols=['Guide gap along shaft','Roof gap at exit','Pocket span along shaft','Width before chamfers','Depth from crown','Opening at drum surface','Axial margin on each side','Fixed roof and bank overlap']
        values=[]
        for k in ['H22','H24']:
            c=self.data[k]['config'];g=self.data[k]['dimensions']
            values.append([c['lane'],c['gap_z'],c['span'],2*c['r'],22-c['seat'],g['mouth'],g['guide_to_pocket_each_mm'],g['bank_into_fixed_roof_mm']])
        for j,name in enumerate(['Dimension',*cols]):
            y=930+38*j
            d.box(1061,y,943,38,navy if not j else pale if j%2 else white)
            d.text(1082,y+26,name,21,not j,white if not j else navy)
            for i,key in enumerate(['H22','H24']):
                d.text(1776+201*i,y+26,key if not j else f'{values[i][j-1]:.2f}',21,True,white if not j else teal,'right')
    def make(self):
        d,c=self.d,self.c
        d.box(0,0,d.W,d.H,white)
        d.box(0,0,d.W,115,navy)
        d.box(0,115,d.W,5,rotor)
        d.text(36,52,f"{c['name']}    /    Fixed chute and cradle drum",41,True,white)
        d.text(37,91,f"H24 section   ·   Size 00 reference capsule   ·   Shaft along Y   ·   Drum Ø 44 × 29.60   ·   Lip height Z = {num(c['lip_z'])} mm",23,False,'#D3E3E7')
        for x,col,text in [(1320,walls,'Housing'),(1504,cover,'Cover'),(1660,rotor,'Drum'),(1810,pill,'Capsule')]:
            d.box(x,45,26,26,col)
            d.text(x+38,67,text,23,True,white)
        self.long_view();self.cross_view();self.pocket();self.plan();self.table()
        d.box(0,1302,d.W,138,pale)
        d.text(36,1342,f'Locate the drum axially. Its 0.40 mm end clearance exceeds the guide margin of {self.g["guide_to_pocket_each_mm"]:.2f} mm per side.',24,True)
        d.text(36,1381,'Fixed roof and bank volumes intersect at the outer edges. Join them as one housing or relieve the mating faces. Pocket and capsule positions are static.',22,False,ink)
        d.text(36,1416,'Dimensions use the shaft center as Z = 0. Section scales differ. The simulation uses ideal surfaces and has no allowance for print variation or bearing play.',21,False,muted)
        d.save()
if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        data=json.loads(Path(arg).read_text())
        name=data['H24']['config']['name'].lower().replace('-','_')
        dest=ROOT/f"sections_{name}_{datetime.now():%y%m%d_%H%M}.pdf"
        if dest.exists():raise FileExistsError(dest)
        Sheet(data,dest).make()

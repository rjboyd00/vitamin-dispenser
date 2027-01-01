"""Trace the direct JSON wall and slot coordinates as vector cross sections."""
import argparse, math, json, subprocess, shutil
from pathlib import Path
from datetime import datetime
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parent
CHUTES=['direct','shelf','track','ledge','relief']
POCKETS=['standard','cradle','scoop']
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

def series(obj):
    if isinstance(obj,dict):
        if 'chute' in obj and 'cavity' in obj and 'cut' in obj:
            yield obj
        else:
            for v in obj.values():yield from series(v)
    elif isinstance(obj,list):
        for v in obj:yield from series(v)

class Diagram:
    W,H=1800,1140
    def __init__(self,dest):
        self.dest=dest
        self.pdf=Canvas(str(dest),pagesize=(self.W,self.H))
        self.pdf.setTitle('Five inlet chutes and three drum pockets')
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
            subprocess.run(['pdftoppm','-png','-singlefile','-scale-to','2250',str(self.dest),str(self.dest.with_suffix(''))],check=True)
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

def disk_height(profile,r):
    # Lowest centered circular gauge that can descend vertically without crossing any edge.
    h=-math.inf
    for (x,z),(u,v) in zip(profile,profile[1:]):
        if x==u:
            if abs(x)<r:h=max(h,max(z,v)+math.sqrt(r**2-x**2))
            continue
        lo=max(-r,min(x,u));hi=min(r,max(x,u))
        if lo>hi:continue
        m=(v-z)/(u-x)
        mx=min(hi,max(lo,r*m/math.hypot(m,1)))
        h=max(h,z+m*(mx-x)+math.sqrt(max(0,r*r-mx*mx)))
    assert 0<h<22
    return h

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
            self.draw([(s*14,52),(s*31,52),(s*31,56),(s*16,56),(s*16,70),(s*14,70)],'#6C95A7',edge,1.5)
    def drum(self,c,show_disk=False):
        cut=clipped(c['cut'])
        a=math.atan2(cut[-1][1],cut[-1][0])
        b=math.atan2(cut[0][1],cut[0][0])
        self.draw([*cut,*arc(22,a,b-2*math.pi,260)],rotor,teal)
        if show_disk:
            r=c['diameter']/2
            height=disk_height(cut,r)
            self.draw([(u,v+height) for u,v in arc(r,0,math.tau,120)],'#FFD888',bronze,1.8)
            self.pdf.setDash(6,6)
            self.draw(arc(22,a,b),None,teal,1.5)
            self.pdf.setDash()
        return cut

def make(data,dest):
    grid={(v['chute'],v['cavity']):v for v in series(data) if v['pill']=='BE1'}
    c0=grid['direct','standard']
    for chute in CHUTES:
        for slot in POCKETS:
            c=grid[chute,slot]
            assert c['cut']==grid['direct',slot]['cut']
            assert all(c[k]==grid[chute,'standard'][k] for k in ['left','right','taper'])
            assert all(c[k]==c0[k] for k in ['drum','lane','diameter','thickness','span','length','seat'])
    d=Diagram(dest)
    d.box(0,0,1800,1140,white)
    d.box(0,0,1800,119,navy)
    d.text(44,54,'Five inlet chutes and three drum pockets',42,True,white)
    d.text(45,94,f"BE1   /   {c0['label']} capsule, {c0['length']:.2f} × {c0['diameter']:.2f} mm     ·     H24 drum, 44 mm diameter     ·     Level shaft",23,False,'#CCE3E6')
    for x,col,s in [(1160,walls,'Housing'),(1346,rotor,'Drum'),(1502,'#FFD888','Capsule gauge')]:
        d.box(x,50,22,22,col)
        d.text(x+32,69,s,23,True,white)
    d.box(0,119,1800,5,rotor)
    d.text(44,168,'Chute profiles',29,True)
    d.text(1755,168,"View along the shaft, with the standard pocket facing up",23,False,muted,'right')
    for i,(key,caption) in enumerate(zip(CHUTES,['Straight taper','Overhanging shelf','Vertical channel','Offset channel','Wider exit'])):
        c=grid[key,'standard']
        x=212+344*i
        d.box(x-164,191,328,338,pale)
        s=Section(d,x,191,328,338,60,6.5)
        s.walls(c)
        s.drum(c)
        s.end()
        d.text(x,566,key.title(),26,True,teal,'center')
        d.text(x,598,caption,22,False,ink,'center',320)
        gap=c['right'][0][0]-c['left'][0][0]
        d.text(x,627,f'{gap:.2f} mm at drum',21,False,muted,'center',320)
    d.box(44,652,1712,2,'#C6D9E0')
    d.text(44,694,'Enlarged pocket profiles',29,True)
    d.text(1755,694,'Gold circles show a centered diameter gauge. Dashes trace the uncut drum.',23,False,muted,'right')
    for i,(key,caption) in enumerate(zip(POCKETS,['Flat floor','Two beveled corners','Sloped trailing wall'])):
        c=grid['direct',key]
        x=324+576*i
        d.box(x-276,717,552,238,pale)
        s=Section(d,x,717,552,238,23.9,17.6)
        cut=s.drum(c,True)
        mouth=cut[-1][0]-cut[0][0]
        s.end()
        d.text(x,996,key.title(),27,True,teal,'center')
        d.text(x,1030,f'{caption}   ·   {mouth:.2f} mm opening',23,False,ink,'center',544)
    d.box(0,1058,1800,82,pale)
    d.text(44,1093,f"All pockets are {22-c0['seat']:.2f} mm deep and {c0['span']:.2f} mm long along the shaft. The guides are {c0['lane']:.2f} mm apart.",22,True)
    d.text(44,1124,'Widths are horizontal distances at the bore or drum surface. Each row uses one scale. These sections show static geometry.',21,False,muted)
    d.save()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',nargs='?',type=Path,default=ROOT.parent/'checks/layout_261230_0026.json')
    args=parser.parse_args()
    dest=ROOT/f"chute_pockets_{datetime.now():%y%m%d_%H%M}.pdf"
    if dest.exists():raise FileExistsError(dest)
    make(json.loads(args.source.read_text()),dest)

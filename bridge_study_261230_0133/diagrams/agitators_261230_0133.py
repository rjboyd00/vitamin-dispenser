"""Compare the commanded geometry of the H24 agitators, in millimeters."""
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
    W,H=1800,1350
    def __init__(self,dest):
        self.dest=dest
        self.pdf=Canvas(str(dest),pagesize=(self.W,self.H))
        self.pdf.setTitle('Agitators and holdbacks for a straight chute')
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

def dims(c,z):
    """Half-width of track and guide at height z above the axle."""
    (_,a),(x,b),(u,v)=c['right']
    l,h=c['taper']
    half=c['lane']/2
    return x+(u-x)*min(1,max(0,(z-b)/(v-b))),half+(c['gap']/2-half)*min(1,max(0,(z-l)/(h-l)))

def top(s,c,z):
    w,h=dims(c,z)
    s.d.box(s.x-s.w/2,s.y,s.w,s.h,walls)
    s.draw([(-w,-h),(-w,h),(w,h),(w,-h)],pale,edge,1.5)
    for sign in (-1,1):
        s.draw([(-w,sign*h),(w,sign*h),(w,sign*21),(-w,sign*21)],'#86A9B9',edge,1.5)

def bar(d,x,y,w,txt,col=navy):
    d.poly([(x,y-6),(x,y),(x+w,y),(x+w,y-6)],None,col,2.5)
    d.text(x+w/2,y-12,txt,17,True,col,'center')

def marker(d,x,y,n,txt):
    d.box(x,y-24,36,32,teal)
    d.text(x+18,y,n,21,True,white,'center')
    d.text(x+51,y,txt,27,True,navy)

class Tool:
    def __init__(self,t):
        x,y,z,u,v,w=t['ends']
        dx,dy,dz=t['axis']
        assert abs(x-u)+abs(w-z)+abs(dy)<1.e-8
        self.start=(x,z)
        self.y1,self.y2=y,v
        self.r=t['radius']
        self.travel=t['stroke']
        self.force=t['limit']
        self.angle=math.degrees(math.atan2(dz,abs(dx)))
        self.target=(x+dx*self.travel,z+dz*self.travel)
        self.length=v-y+2*self.r
        self.center=(v+y)/2
    def show(self,s,overhead=False):
        a,b=self.start,self.target
        s.dash()
        if overhead:
            s.capsule((a[0],self.y1),(a[0],self.y2),self.r,'#FFF6F0',rust)
        else:
            s.disc(*a,self.r,'#FFF6F0',rust)
        s.dash(False)
        if overhead:
            s.capsule((b[0],self.y1),(b[0],self.y2),self.r,orange,rust)
            s.arrow((a[0],self.center),(b[0],self.center),navy,2.9,10.5)
        else:
            s.disc(*b,self.r,orange,rust)
            s.arrow(a,b,navy,3.5,12)

def entrance(d,x,n,title,c,desc):
    p=Tool(c['tools'][0])
    assert p.force==.14
    marker(d,x,240,n,title)
    for i,(dx,cap) in enumerate([(135,'End view'),(417,'Overhead at target')]):
        d.text(x+dx,278,cap,21,True,muted,'center')
        s=Section(d,x+dx,296,270,294,17.5 if i else 53.8,8.4)
        s.frame()
        if i:top(s,c,p.target[1])
        else:
            s.walls(c)
            s.drum(c)
            # Width between vertical walls.
            s.arrow((0,27.9),(4.8,27.9),muted,2,8)
            s.arrow((0,27.9),(-4.8,27.9),muted,2,8)
            s.label(0,31.0,'9.75',19,muted)
        p.show(s,bool(i))
        s.end()
    d.text(x,628,f"{p.travel:.1f} mm stroke, {abs(p.angle):.0f}° {'up' if p.angle>0 else 'down'}   ·   {p.length:.1f} mm bar",23,True,teal,bound=550)
    d.text(x,661,desc,21,False,ink,bound=550)

def holdback(d,x,n,title,c):
    p=Tool(c['tools'][1])
    assert p.force==.18
    marker(d,x,803,n,title)
    s=Section(d,x+211,831,422,326,31.55,16)
    s.frame()
    s.walls(c)
    s.drum(c)
    r=c['diameter']/2
    s.disc(0,c['seat']+r,r,pill,bronze)
    s.label(0,c['seat']+r,'Size 00',21,bronze)
    p.show(s)
    gap=p.target[0]-p.r-c['left'][0][0]
    # Dimension from the opposite sidewall to the nearest point on the extended tool.
    z=p.target[1]
    a=c['left'][0][0]
    u=a+gap
    s.arrow(((a+u)/2,z),(a,z),navy,2,9)
    s.arrow(((a+u)/2,z),(u,z),navy,2,9)
    s.label((a+u)/2,z+1.62,f'{gap:.2f}',20,navy)
    s.end()
    x+=451
    direction='horizontal' if not p.angle else f'{p.angle:.0f}° up'
    d.text(x,873,f'{p.travel:.1f} mm stroke, {direction}',24,True,teal,bound=390)
    d.text(x,916,f'{2*p.r:.1f} mm diameter',22,False,ink)
    d.text(x,950,f'{p.length:.1f} mm overall length',22,False,ink)
    d.text(x,984,f'{gap:.2f} mm gap at target',22,False,ink)
    lines=['The brake moves sideways','to press the next capsule','toward the opposite wall.'] if not p.angle else ['The lower finger moves inward','and up to lift the next capsule','away from the closing edge.']
    for i,line in enumerate(lines):
        d.text(x,1050+32*i,line,22,False,muted,bound=390)

def draw(config,dest):
    entries={c['agitator']:c for c in config if c['agitator']!='still'}
    stops={c['stop']:c for c in config if c['stop']!='free'}
    assert all(c['pill']=='size00' and c['chute']=='track' and c['cavity']=='cradle' and c['dwell']==.56 for c in config)
    d=Diagram(dest)
    d.box(0,0,d.W,d.H,white)
    d.box(0,0,d.W,120,navy)
    d.box(0,120,d.W,5,rotor)
    d.text(44,55,'Capsule feed motions',44,True,white)
    d.text(46,95,'Straight track    /    H24 cradle    /    Size 00 capsule, 23.4 × 8.56 mm    /    Dimensions in mm',23,False,'#CCE3E6')
    for x,col,s in [(1123,'#FFF6F0','Retracted'),(1343,orange,'Target'),(1520,pill,'Seated capsule')]:
        d.box(x,49,23,23,col)
        d.text(x+34,69,s,22,True,white)
    d.text(44,176,'Entrance agitators',32,True)
    d.text(1756,175,'Two in-and-out strokes in 350 milliseconds     ·     0.14 N drive limit',23,False,muted,'right')
    for i,(key,title,desc) in enumerate([('lift','Broad lifter','A centered bar lifts across the chute.'),('toe','Offset lifter','The short bar sits 6.25 mm off center.'),('rake','Downward rake','A centered bar sweeps toward the throat.')]):
        entrance(d,44+i*580,str(i+1),title,entries[key],desc)
    d.box(44,695,1712,2,'#CBDCE1')
    d.text(44,744,'Holdbacks at the drum',32,True)
    d.text(1756,743,'Extend after 395 milliseconds     ·     Start retracting at 47° of drum rotation     ·     0.18 N drive limit',23,False,muted,'right')
    holdback(d,44,'A','Side brake',stops['brake'])
    holdback(d,915,'B','Lifting finger',stops['finger'])
    d.box(0,1190,d.W,160,pale)
    d.text(44,1232,'Both holdbacks leave less room than the 8.56 mm capsule diameter at full travel.',25,True)
    d.text(44,1274,'The arrows show commanded motion. Contact with a capsule can stop a slider early. The next capsule is omitted for clarity.',22,False,ink)
    d.text(44,1311,'Timing starts when the pocket reaches the top. End views look along the shaft. The drive mechanisms and wall slots are omitted.',22,False,ink)
    d.save()

if __name__=='__main__':
    src=ROOT/'tool_paths_261230_0134.json'
    dest=ROOT/f'feeder_motion_{datetime.now():%y%m%d_%H%M}.pdf'
    if dest.exists():raise FileExistsError(dest)
    draw(json.loads(src.read_text()),dest)

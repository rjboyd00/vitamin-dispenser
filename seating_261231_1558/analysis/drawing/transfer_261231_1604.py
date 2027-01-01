"""Draw the four actual transfer meshes and a recorded transverse slice of turn 6.
From the study root, run with Python 3, NumPy, SciPy, ReportLab, Arial or DejaVu Sans, and pdftoppm.
"""
import json
import math
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.spatial import ConvexHull
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'source'))
from changes_261231_1602 import shape, variants, CHANGES, engine

W,H=1500,1150
PAGE='#FFFFFF'
INK='#122E43'
SUB='#39576D'
LIGHT='#D5E3E9'
MACHINE='#DCE6ED'
ROTOR='#325069'
PLATE='#F1F6F8'
TEAL='#007765'
GOLD='#FFB439'
BROWN='#995512'
PINK='#C23F66'
PURPLE='#7744B3'
BLUE='#155DBC'
GREY='#738C9D'
for folder,font,bold in [('/System/Library/Fonts/Supplemental','Arial','Arial Bold'),
                         ('/usr/share/fonts/truetype/dejavu','DejaVuSans','DejaVuSans-Bold')]:
    if (Path(folder)/(font+'.ttf')).is_file():
        for key,name in [('regular',font),('bold',bold)]:
            pdfmetrics.registerFont(TTFont(key,str(Path(folder)/(name+'.ttf'))))
        break
else:
    raise FileNotFoundError('Install Arial or DejaVu Sans.')

def hull(verts):
    v=np.unique(verts,axis=0)
    return v[ConvexHull(v).vertices]

class Drawing:
    def __init__(self,path):
        self.pdf=Canvas(str(path),pagesize=(W,H),pageCompression=1)
        self.pdf.setTitle('How sliding supports hold the next capsule')
        self.pdf.setAuthor('Dispenser simulation study')
        self.pdf.setLineJoin(1)
        self.pdf.setLineCap(1)

    def text(self,x,y,s,size=17,color=INK,bold=False,align='left',limit=None):
        key='bold' if bold else 'regular'
        width=pdfmetrics.stringWidth(s,key,size)
        if limit is not None:
            assert width<=limit,(s,round(width,1),limit)
        self.pdf.setFont(key,size)
        self.pdf.setFillColor(HexColor(color))
        self.pdf.drawString(x-{'left':0,'center':.5,'right':1}[align]*width,H-y,s)

    def rect(self,x,y,w,h,color):
        self.pdf.setFillColor(HexColor(color))
        self.pdf.rect(x,H-y-h,w,h,stroke=0,fill=1)

    def poly(self,points,fill=None,edge=None,width=1,dash=None):
        path=self.pdf.beginPath()
        for k,(x,y) in enumerate(points):
            (path.lineTo if k else path.moveTo)(x,H-y)
        if fill:
            path.close()
            self.pdf.setFillColor(HexColor(fill))
        if edge:
            self.pdf.setStrokeColor(HexColor(edge))
            self.pdf.setLineWidth(width)
        if dash:self.pdf.setDash(dash)
        self.pdf.drawPath(path,stroke=int(bool(edge)),fill=int(bool(fill)))
        self.pdf.setDash()

    def line(self,a,b,color=SUB,width=1,dash=None):
        self.poly([a,b],edge=color,width=width,dash=dash)

    def arrow(self,a,b,color=INK,width=2,tip=7,head=True):
        a,b=np.array(a),np.array(b)
        u=(b-a)/np.linalg.norm(b-a)
        v=np.array([-u[1],u[0]])
        self.line(a,b-u*tip*.7,color,width)
        self.poly([b,b-u*tip+v*tip*.52,b-u*tip-v*tip*.52],color)

    def dot(self,x,y,r,color):
        self.pdf.setFillColor(HexColor(color))
        self.pdf.circle(x,H-y,r,fill=1,stroke=0)

    def clip(self,x,y,w,h):
        self.pdf.saveState()
        path=self.pdf.beginPath()
        path.rect(x,H-y-h,w,h)
        self.pdf.clipPath(path,stroke=0,fill=0)

    def endclip(self):
        self.pdf.restoreState()

    def save(self):
        self.pdf.showPage()
        self.pdf.save()

def cross_section(q,r,h):
    """Intersection of a finite spherocylinder with y=0 where the cylinder spans the plane."""
    c,u=np.asarray(q[:3],float),np.asarray(q[3:],float)
    u=u/np.linalg.norm(u)
    mid=c-u*c[1]/u[1]
    a=np.linspace(0,2*np.pi,144,endpoint=False)
    rays=np.c_[np.cos(a),np.zeros(len(a)),np.sin(a)]
    points=mid+r*rays/np.sqrt(1-(rays@u[:,None])**2)
    assert np.max(np.abs((points-c)@u))<h
    return points[:,[0,2]]

class Recorded:
    def __init__(self):
        with np.load(ROOT/'traces/screen/stock_fork__155941.npz',allow_pickle=False) as z:
            self.parts=json.loads(str(z['parts']))
            self.pack=json.loads(str(z['pack']))
            self.row=json.loads(str(z['rows']))[5]
            self.time=z['t'].astype(float)
            self.slide=z['slide'].astype(float)
        assert self.parts==json.loads(json.dumps(shape('stock_fork','H24')))
        assert self.row['turn']==6 and self.row['front_id']==4 and self.row['other_n']==8
        assert self.row['other_hit']==0 and self.row['guard_deg']>=45 and self.row['support_peak']>0
        assert self.pack['pill']=='BG1' and self.pack['diameter']==8.4
        self.stroke=engine.motion('stock_fork')[-1]
        self.geometry=[]
        for part in self.parts:
            v=np.asarray(part['vertices'])
            if v[:,1].max()<=0 or v[:,1].min()>=0:continue
            assert np.allclose(np.unique(v[v[:,1]<0][:,[0,2]],axis=0),np.unique(v[v[:,1]>0][:,[0,2]],axis=0))
            verts=hull(v[:,[0,2]])
            if part['move'] in (5,6):
                assert np.isclose(min(abs(verts[:,0])),5.05)
                assert np.allclose([min(v[:,1]),max(v[:,1]),min(v[:,2]),max(v[:,2])],[-12,12,22.85,24.85])
            self.geometry.append((part,verts))
        assert np.isclose(2*(5.05-self.stroke),3.3)
        assert len([p for p,v in self.geometry if p['move'] in (5,6)])==2

    def frame(self,target):
        i=np.argmin(abs(self.time[:,0]-target))
        row=self.time[i]
        bodies=row[2:-8].reshape(-1,6)
        angle=row[1]-10*math.pi
        print('frame',i,'time',round(row[0],5),'degrees',round(math.degrees(angle),4),'travel',round(self.slide[i],5))
        return angle,self.slide[i],bodies[[self.row['front_id'],self.row['other_n']]]

    def section(self,d,left,y,width,height,target,step):
        theta,travel,bodies=self.frame(target)
        assert abs(travel-[0,3.4,3.4,0][step])<1e-4
        cs,sn=math.cos(theta),math.sin(theta)
        scale=width/44.0
        def screen(x,z):return left+scale*(21.25+x),y+scale*(34.2-z)
        def draw(v,fill,edge=None,thick=1):
            d.poly([screen(*p) for p in v],fill,edge,thick)
        d.rect(left,y,width,height,PLATE)
        d.clip(left,y,width,height)
        for part,verts in self.geometry:
            move=part['move']
            if move in (5,6):
                x=travel*(1 if move==5 else -1)
                draw(verts+[x,0],TEAL,TEAL,.6)
            elif part['rotor']:
                draw(verts@np.array([[cs,-sn],[sn,cs]]),ROTOR,ROTOR,.6)
            else:
                draw(verts,MACHINE,MACHINE,.55)
        r=self.pack['diameter']/2
        h=self.pack['length']/2-r
        for j,q in enumerate(bodies):
            v=cross_section(q,r,h)
            draw(v, [GOLD,PINK][j],[BROWN,'#942349'][j],1.45)
            x,z=screen(*v.mean(axis=0))
            d.text(x,z+6,['1','2'][j],20,[INK,PAGE][j],True,'center')
        if step in (0,1,3):
            for sign in [-1,1]:
                p,q=(([12,7],[13,8],[7,12])[{0:0,1:1,3:2}[step]])
                if step==1:
                    d.line(screen(sign*11,23.85),screen(sign*9.5,23.85),PAGE,2.4)
                else:
                    d.arrow(screen(sign*p,23.85),screen(sign*q,23.85),PAGE,2.4,7)
        if step in (1,2):
            for sign in [-1,1]:
                d.line(screen(sign*9.7,23.85),screen(sign*11,23.85),PAGE,2.4)
        if step==2:
            path=np.array([screen(10*np.sin(t),10*np.cos(t)) for t in np.linspace(-.13,.88,34)])
            d.poly(path[:-3],edge=PAGE,width=2.2)
            d.arrow(path[-4],path[-1],PAGE,2.1,8.5)
        d.endclip()

def title(d):
    d.text(46,48,'How sliding supports hold the next capsule',37,INK,True)
    d.text(W-46,44,'DRUM FEEDER    /    SIMULATED MOTION',15,TEAL,True,'right')
    d.text(46,84,'Two beveled supports slide inward 3.40 mm each. They lift the next capsule while the drum carries the first one away.',21,SUB)
    d.line((46,108),(W-46,108),LIGHT,1.5)
    d.text(46,142,'End view through the drum center',23,INK,True)
    for x,c,s in [(636,GOLD,'1   In the pocket'),(837,PINK,'2   Next capsule'),(1041,TEAL,'Sliding supports'),(1243,ROTOR,'Rotating drum')]:
        d.dot(x,136,7.5,c)
        d.text(x+16,142,s,17,INK,True)

def top(d,record):
    labels=[('1    Open','10.10 mm between tips'),('2    Closed','3.30 mm between tips'),
            ('3    Turning','Drum has turned 45.1°'),('4    Retracted','The next capsule lowers')]
    centers=[13.525,13.690,13.880,14.010]
    for i,(label,caption) in enumerate(labels):
        x=46+357*i
        d.text(x,181,label,19,INK,True)
        d.text(x+337,181,f'{centers[i]:.3f} s',16,SUB,False,'right')
        record.section(d,x,195,337,275,centers[i],i)
        d.text(x+168.5,498,caption,18,INK,True,'center')
    d.text(46,534,'Support timing',17,TEAL,True)
    d.text(201,534,'Insert over 120 ms, finish 40 ms before rotation, hold until 200 ms after rotation starts, then withdraw over 120 ms.',17,SUB)
    d.text(46,562,'Recorded example',17,TEAL,True)
    d.text(211,562,'Stock ramp, seed 155941, turn 6. The 8.40 mm follower stayed clear of the drum through its first 45° in this simulation.',17,SUB)
    d.line((46,586),(W-46,586),LIGHT,1.5)

class Ramp:
    def __init__(self,variant):
        self.name=variant.name
        pieces=shape(self.name,'H24')
        arrays={o['id']:np.array(o['vertices']) for o in pieces}
        self.treads=[]
        for m in (1,2):
            edge=[]
            for o in pieces:
                if o['role']=='capped_v' and o['move']==m:
                    v=np.array(o['vertices'])
                    inner=v[np.isclose(abs(v[:,0]),1.4)&(v[:,2]>5)]
                    assert len(inner)==2
                    edge.extend(inner[np.argsort(inner[:,1]),1:])
            self.treads.append(np.array(edge))
        self.roof=[]
        for i in [66,67]:
            v=arrays[i]
            self.roof.extend(np.unique(v[v[:,2]<60,1:],axis=0))
        self.roof=np.unique(self.roof,axis=0)
        floor=arrays[62]
        self.floor=np.unique(floor[floor[:,2]>23,1:],axis=0)
        self.drop=self.floor[0,1]-self.floor[1,1]
        self.run=self.floor[1,0]-self.floor[0,0]
        self.flat=np.min(abs(arrays[64][:,0]))+np.min(abs(arrays[63][:,0]))
        self.height=self.roof[-1,1]-self.floor[-1,1]
        self.angle=math.degrees(math.atan(self.drop/self.run))
        assert np.allclose(self.floor[:,0],[-21.675,-12.675])
        assert np.allclose([self.run,self.drop,self.flat],[9,variant.drop,2*variant.flat])
        print(self.name,'fall',round(self.drop,3),'angle',round(self.angle,3),'bottom width',self.flat,'exit height',round(self.height,3))

    def side(self,d,x,y):
        w,h=337,255
        scale=w/34.
        def pos(a,z):return x+(a+41.2)*scale,y+h-(z-21)*scale
        d.rect(x,y,w,h,PLATE)
        d.clip(x,y,w,h)
        roof=[pos(*v) for v in self.roof]
        d.poly([pos(-30,90)]+roof+[pos(-12.675,90)],MACHINE)
        d.poly(roof,edge=GREY,width=2.1)
        d.line(pos(-12.675,20),pos(-12.675,50),GREY,1.3,[4,4])
        d.text(*pos(-11.95,29.1),'Lip',15,SUB,True)
        d.poly([pos(*v) for v in [(-21.675,23),*self.floor,(-12.675,23)]],'#CCEBE4')
        d.poly([pos(*v) for v in self.floor],edge=TEAL,width=4.7)
        d.poly([pos(-70,4),*[pos(*v) for v in self.treads[0]],pos(-24.725,4)],'#D8E5F9')
        d.poly([pos(*v) for v in self.treads[0]],edge=BLUE,width=3.2)
        d.poly([pos(*v) for v in self.treads[1]],edge=PURPLE,width=2.35,dash=[5,3.3])
        d.arrow(pos(-38.85,38.8),pos(-30.3,38.8),SUB,2.1,8)
        d.text(*pos(-38.85,40.2),'Feed',16,SUB,True)
        for u in [-21.675,-12.675]:
            d.line(pos(u,30.6),pos(u,32),TEAL,1.6)
        d.line(pos(-21.675,31.3),pos(-12.675,31.3),TEAL,1.4)
        d.text(*pos(-17.175,32.3),'9 mm',16,TEAL,True,'center')
        d.endclip()

    def draw(self,d,i):
        x=46+357*i
        d.text(x,710,self.name.capitalize(),22,INK,True)
        d.text(x+337,710,f'{self.angle:.1f}° downhill',17,TEAL,True,'right')
        self.side(d,x,723)
        for j,(name,val) in enumerate([('Ramp fall',self.drop),('Flat width',self.flat),('Height at lip',self.height)]):
            y=1007+29*j
            d.text(x+2,y,name,17,SUB)
            d.text(x+335,y,f'{val:.2f} mm',17,INK,True,'right')

def bottom(d):
    d.text(46,625,'Four ways to lead into the pocket',24,INK,True)
    for i,(x,name,color) in enumerate([(600,'Left rail',BLUE),(768,'Right rail',PURPLE),(953,'Fixed ramp',TEAL),(1155,'Cover',GREY)]):
        d.line((x,619),(x+34,619),color,3.4,[5,3] if i==1 else None)
        d.text(x+45,625,name,17,INK,True)
    d.text(46,661,'Side view at the same scale across all four designs. The lines show both inner tooth edges at their neutral positions and the ramp centerline.',17.5,SUB)
    for i,v in enumerate(variants):Ramp(v).draw(d,i)
    d.line((46,1086),(W-46,1086),LIGHT,1.4)
    d.text(46,1114,'Each shape was simulated with and without the supports. Flat width spans the bottom of the V. Height at the lip is measured from floor to cover.',17,INK)
    d.text(46,1138,'The supports translate in straight slots. Their motion is prescribed in the model. Physical performance and tolerances remain unverified.',15.5,SUB)

def main():
    dest=Path(__file__).with_suffix('.pdf')
    d=Drawing(dest)
    record=Recorded()
    title(d)
    top(d,record)
    bottom(d)
    d.save()
    subprocess.run(['pdftoppm','-png','-singlefile','-scale-to','2250',str(dest),str(dest.with_suffix(''))],check=True)
    print(dest)

if __name__=='__main__':main()


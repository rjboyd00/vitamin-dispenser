"""Dimensioned static views of the matched contact prisms."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from report_261230_1546 import Canvas,HexColor,navy,ink,teal,slate,pale,white
from feed_261230_1530 import shape,stamp
import math
folder=Path(__file__).parent
def create():
    file=folder/f'rail_drawing_{stamp()}.pdf'
    assert not file.exists()
    c=Canvas(str(file),pagesize=(780,478))
    c.setTitle('Stepped V | First print')
    def text(x,y,s,sz=11,col=ink,b=False,mid=False):
        c.setFont('B' if b else 'A',sz);c.setFillColor(HexColor(col))
        (c.drawCentredString if mid else c.drawString)(x,478-y,s)
    def poly(pts,col,edge=white):
        p=c.beginPath()
        for i,(x,y) in enumerate(pts):(p.lineTo if i else p.moveTo)(x,478-y)
        p.close()
        c.setFillColor(HexColor(col));c.setStrokeColor(HexColor(edge));c.setLineWidth(.65)
        c.drawPath(p,fill=1,stroke=1)
    def line(x,y,a,b,col):
        c.setStrokeColor(HexColor(col));c.setLineWidth(1)
        c.line(x,478-y,a,478-b)
    for size,diam in [('H24',8.56),('H22',7.6)]:
        rail=[o for o in shape('vslow15',size) if o['move'] in (1,2)]
        text(28,29,'OPEN DISPENSER     /     STATIC FIT CHECK     /     '+size,10,teal,True)
        text(28,60,'Two orbiting halves shown at rest',23,navy,True)
        text(28,82,'Five teeth per side. The taller end faces the drum. Both bases lie flat for printing.',12)
        def project(p):
            x,y,z=p;y+=70.15;z-=4.2
            return 123+6.4*(.62*x+.785*y),387+6.4*(.495*x-.391*y-.777*z)
        for side,palette in [(1,['#274D83','#375F99','#80B4EF','#B0D4FD']),(2,['#9C4332','#B65037','#F3916C','#FFC6A8'])]:
            for o in reversed([o for o in rail if o['move']==side]):
                v=list(map(project,o['vertices']))
                for idx,k in [([0,1,3,2] if side==1 else [8,9,11,10],0),([0,1,5,9,8],1),([1,3,7,5],2),([5,7,11,9],3)]:
                    poly([v[i] for i in idx],palette[k],palette[0])
        text(33,435,'LOW END',10,slate,True)
        text(371,122,'TO DRUM',10,slate,True)
        poly([(497,103),(754,103),(754,415),(497,415)],pale)
        text(626,130,'END VIEW',10,teal,True,True)
        w=diam+1.5;r=diam/2
        s=11;cx=626;yy=276
        d=w/2-1.4
        def pt(x,h):return cx+s*x,yy-s*h
        for sign,pal in [(-1,'#639BDA'),(1,'#EF8C68')]:
            poly([pt(sign*x,h) for x,h in [(1.4,0),(w/2,d),(9.45,d),(9.45,-5),(1.4,-5)]],pal,navy)
        center=pt(0,r*math.sqrt(2)-1.4)
        c.setFillColor(HexColor('#FFF1BD'));c.setStrokeColor(HexColor('#905E00'))
        c.circle(center[0],478-center[1],r*s,stroke=1,fill=1)
        text(626,center[1]+4,f'Ø {diam:.2f}',11,navy,True,True)
        for val,yp,lab,ref in [(w,157,'mouth',yy-d*s),(2.8,351,'slot',yy+5*s)]:
            a,b=cx-val*s/2,cx+val*s/2
            line(a,yp,b,yp,navy)
            for xx in [a,b]:line(xx,yp-3 if ref>yp else yp+3,xx,ref,slate)
            text(626,yp-7 if ref>yp else yp+16,f'{val:.2f} mm {lab}',11,navy,True,True)
        text(626,387,'90° included angle',11,teal,True,True)
        text(626,403,'Lower rail bodies cropped in end view',9,slate,False,True)
        text(28,460,'Print at actual size. Keep the outer faces 18.90 mm apart. The files contain two loose rails without drive hardware.',11,ink)
        c.showPage()
    c.save()
    print(file)
if __name__=='__main__':create()

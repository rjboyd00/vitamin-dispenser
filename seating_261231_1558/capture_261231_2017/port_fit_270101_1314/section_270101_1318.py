"""Draw a section through the inlet lip plane and the archived alignment offsets."""
from ports_270101_1317 import HERE,STAMP,RAYS,csv,np
from PIL import Image, ImageDraw, ImageFont
rows=list(csv.DictReader((HERE/f'trial_{STAMP}.csv').open()))
assert len(rows)==864
im=Image.new('RGB',(3020,1670),'#EFF4F5')
d=ImageDraw.Draw(im)
navy='#173747';gray='#526C79';teal='#05796D';burnt='#AC481E';red='#8D1520'
def txt(x,y,t,k=19,col=navy,bold=True,anchor='lm'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',k*2)
    d.text((x*2,y*2),t,col,font=font,anchor=anchor)
def line(x,y,a,b,col,width=2):d.line((x*2,y*2,a*2,b*2),fill=col,width=width)
def circle(x,y,r,fill,edge=None,w=2):d.ellipse(((x-r)*2,(y-r)*2,(x+r)*2,(y+r)*2),fill=fill,outline=edge,width=w)
def card(x,y,w,h):d.rounded_rectangle((x*2,y*2,(x+w)*2,(y+h)*2),24,fill='white')
txt(32,43,'Wider optical ports remove one source of false blockage',33)
txt(33,88,'The 1.00 mm holes clear every sampled beam offset. One offset can still put the beam in the path of a displaced drum.',21,gray,False)
card(26,125,600,600);card(644,125,840,600)
txt(48,164,'864 simulated alignment offsets',22)
cx,cy,scale=326,426,591
line(96,cy,557,cy,'#B7CED2');line(cx,200,cx,650,'#B7CED2')
for r,col in [(.35,teal),(.15,burnt)]:circle(cx,cy,r*scale,None,col,4)
for row in rows:
    x=cx+scale*float(row['dx']);y=cy-scale*float(row['dz'])
    bad=float(row['drum_mm'])<0
    circle(x,y,6 if bad else 2.5,red if bad else burnt if float(row['small_mm'])<0 else '#6F93A3')
txt(322,198,'+Z',15,gray,True,'rm');txt(563,cy,'+X',15,gray)
txt(48,672,'Small ring    /    Ø0.60 mm bore',17,burnt)
txt(48,701,'Large ring    /    Ø1.00 mm bore',17,teal)
txt(666,164,'Remaining material at the inlet lip',22)
txt(666,201,'Carrier lip at Y −12.675 mm, excluding the raised side banks',18,gray,False)
X=lambda x:1060+77*x
Z=lambda z:268+(24-z)*77
d.rectangle((2*X(-4.875),2*Z(24),2*X(4.875),2*Z(22.6)),fill='#668799')
for x,z in RAYS:
    circle(X(x),Z(z),77*.5,'white')
    circle(X(x),Z(z),77*.5,None,teal,3)
    circle(X(x),Z(z),77*.15,'#E29A44')
line(X(.0),Z(24),X(0),Z(23.15),'white',4)
for z in (24,23.15):line(X(-.13),Z(z),X(.13),Z(z),'white',4)
txt(X(.22),Z(23.57),'0.85 mm',18,'white')
txt(666,474,'Green rings mark the drills. Gold spots show the nominal light paths.',18,gray,False)
txt(666,509,'The bottom of the lip is open under each ray. The plate behind it',18,gray,False)
txt(666,537,'has three complete bores through its 4 mm thickness.',18,gray,False)
line(667,575,1452,575,'#CBDADC')
for x,num,label in [(680,'99','Old aperture risks'),(955,'0','New aperture risks'),(1228,'1','Drum risk')]:
    txt(x,623,num,38,teal if num=='0' else burnt)
    txt(x,676,label,18)
txt(30,764,'Minimum aperture clearance is 0.064 mm with the larger holes. The thinnest material above a hole is 0.85 mm.',21)
txt(30,804,'Assumptions include 0.15 mm beam radius, 0.295 mm maximum drum offset, and parallel rays. Physical alignment remains untested.',17,gray,False)
with (HERE/f'section_270101_1318.png').open('xb')as out:im.resize((1510,835),Image.Resampling.LANCZOS).save(out,format='png')

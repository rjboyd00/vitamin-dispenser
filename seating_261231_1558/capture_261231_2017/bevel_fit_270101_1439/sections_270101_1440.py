"""Draw six transverse profiles in common coordinates from the checked solids."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json,math
D=Path(__file__).resolve().parent
raw=json.loads((D/'fits_270101_1439.json').read_text())['variants']
q=2
im=Image.new('RGB',(q*1800,q*1260),'#F7F8F5')
d=ImageDraw.Draw(im)
ink='#193142';dark='#2C4859';faint='#C5D3D6';teal='#00877B';rust='#B64F29'
def point(x,y):return round(q*x),round(q*y)
def text(x,y,message,size=22,col=ink,anchor='mm',bold=False):
    file='Arial Bold.ttf'if bold else 'Arial.ttf'
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+file,q*size)
    d.text(point(x,y),message,font=font,anchor=anchor,fill=col)
def line(a,b,col=ink,width=1):d.line([point(*a),point(*b)],fill=col,width=max(1,round(width*q)))
def measure(x1,x2,y,label):
    line((x1,y),(x2,y))
    for x,s in ((x1,1),(x2,-1)):
        d.polygon([point(x,y),point(x+s*9,y-4),point(x+s*9,y+4)],ink)
    text((x1+x2)/2,y-20,label,21,ink,'mm',True)
def section(rib,x,y,color):
    sec=rib['section']
    z=sec[0][1]
    scale=49
    ytop=y-(21.28-z)*scale
    toe=rib['toe'];knee=y-rib['rise']*scale
    lo=min(x-4.58*scale,x+4.58*scale)
    d.rectangle([point(lo,y),point(x+4.58*scale,y+24)],fill=dark)
    for i in (-1,1):
        d.polygon([point(x+i*a*scale,y-(b-z)*scale)for a,b in sec],dark)
        d.polygon([point(x+i*a*scale,y-h*scale)for a,h in ((toe,0),(3.385,0),(3.385,rib['rise']))],color)
    for v in range(int(ytop),int(y)-12,15):line((x,v),(x,v+7),faint,1.5)
    measure(x-3.385*scale,x+3.385*scale,ytop-10,'6.770')
    measure(x-toe*scale,x+toe*scale,y-14,f'{2*toe:.3f}')
    for yy in [knee,y]:line((x+4.58*scale+2,yy),(x+4.58*scale+24,yy),color)
    line((x+4.58*scale+16,knee),(x+4.58*scale+16,y),color,1.5)
    text(x,y+53,f"Rise {rib['rise']:.3f}     •     ΔX/ΔZ {rib['dx_dz']:.4f}",22,color,'mm',True)
text(48,52,'One rotor, six interchangeable inserts',43,ink,'lm',True)
text(1745,55,'INERT BENCH STUDY    /    mm',24,dark,'rm',True)
text(50,103,'Transverse cuts at Y = 0. Colored material shows the two wedges added to the original 6.770 mm opening.',26,ink,'lm')
for j,t in enumerate([225,270,300]):
    cx=304+589*j
    text(cx,160,f'Toe  ±{t/100:.2f}',28,ink,'mm',True)
    for family,base,tint in [('bevel',557,teal),('slope',1014,rust)]:
        section(raw[family+str(t)],cx,base,tint)
for x in [599,1189]:line((x,145),(x,1085),faint)
for title,y,color in [('A    /    Lower bevel, then a vertical wall',213,teal),('B    /    One incline to the top of the rib',669,rust)]:
    line((40,y),(606,y),color,2); line((1192,y),(1750,y),color,2)
    text(900,y,title,25,color,'mm',True)
line((48,1100),(1750,1100),faint,2)
text(50,1143,'Shelf Z 16.10346    •    rib top Z 21.280    •    outside X ±4.580    •    straight upper wall thickness 1.195',24,dark,'lm',True)
text(50,1190,'The bevel runs from Y −12.200 to +3.105. The lower tongue and screw bore are below this section. Keep the shaft axis at X = Z = 0.',23,ink,'lm')
text(50,1230,'A corresponds to separate convex pieces. B follows the convex hull of each complete rib. Both use the same shelf, rear stop, and retention hardware.',22,ink,'lm')
with (D/'sections_270101_1440.png').open('xb')as f: im.resize((1800,1260),Image.Resampling.LANCZOS).save(f,format='PNG')

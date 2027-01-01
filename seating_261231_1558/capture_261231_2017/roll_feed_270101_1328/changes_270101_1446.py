"""Paired differences against the original trajectory. Render from saved estimates only."""
from pathlib import Path
import csv
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
with (D/'paired_270101_1445.csv').open()as src:
    results={(r['group'],r['after'],r['measure']):r for r in csv.DictReader(src)if r['before']=='stock'}
scale=2
image=Image.new('RGB',(1600*scale,870*scale),'#FBFBF9')
p=ImageDraw.Draw(image)
ink='#182D42';muted='#4A6270';fine='#D5DFDF';teal='#007D75';orange='#A34418'
def xy(x,y):return round(scale*x),round(scale*y)
def text(x,y,t,size=23,color=ink,bold=False,anchor='lm'):
    file='Arial Bold.ttf'if bold else 'Arial.ttf'
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+file,size*scale)
    p.text(xy(x,y),t,font=f,fill=color,anchor=anchor)
def line(x,y,u,v,col,w=2):p.line([xy(x,y),xy(u,v)],fill=col,width=scale*w)
def rect(x,y,u,v,col):p.rectangle((xy(x,y),xy(u,v)),fill=col)
text(45,54,'What changes when the drum starts at the loading angle?',39,bold=True)
text(45,103,'Difference from the original −65° start, in percentage points. Bars show 95% paired intervals by model.',25,muted)
def number(x):return f'{x:+.1f}'.replace('-','−')
axes=[(565,'counted_one','One counted exit',orange),(1200,'safe_check','Full pass',teal)]
for x,key,t,col in axes:
    text(x,162,t,28,col,True,'mm')
    for j in [-10,-5,0,5,10]:
        text(x+20*j,202,('+'if j>0 else '')+str(j).replace('-','−'),20,muted,False,'mm')
    text(x+321,202,'Change',20,muted,False,'mm')
for u,v,t in [(224,321,'All three inserts   ·   C + D   ·   96 models   ·   864 starts'),
              (339,545,'Narrow insert   ·   C + D   ·   32 models   ·   288 starts'),
              (563,769,'Narrow insert   ·   fresh E   ·   36 models   ·   324 starts')]:
    rect(36,u,1564,u+40,'#E9F0F1')
    text(48,u+20,t,22,ink,True)
    for x,*_ in axes:
        for j in [-10,-5,0,5,10]:
            line(x+20*j,u+40,x+20*j,v,muted if not j else fine,2 if not j else 1)
labels={'park':'Parked only','three':'Parked + full incline','corner':'Parked + lower bevel'}
for name,rows in [('all_CD',[294]),('narrow_CD',[410,465,520]),('narrow_E',[634,689,744])]:
    for (arm,label),y in zip(labels.items(),rows):
        text(48,y,label,24)
        for x,key,_,color in axes:
            r=results[name,arm,key]
            a,b,c=(float(r[j])for j in ('low95_pp','delta_pp','high95_pp'))
            assert -10<=a<=b<=c<=12
            for u in (a,c):line(x+u*20,y-8,x+u*20,y+8,color,3)
            line(x+a*20,y,x+c*20,y,color,3)
            p.ellipse((xy(x+20*b-8,y-8),xy(x+20*b+8,y+8)),fill=color)
            text(x+321,y,number(b),25,color,True,'mm')
text(48,820,'A full pass also requires seating, follower clearance, a completed turn, and the fault checks. Simulated outcomes only.',22,muted)
with (D/'changes_270101_1446.png').open('xb')as out:image.resize((1600,870),Image.Resampling.LANCZOS).save(out,format='PNG')

"""Dimension view of the 1.40 split, mm. Front projection and expanded detail."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent
im=Image.new('RGB',(1500,820),'#FAFAF6')
d=ImageDraw.Draw(im)
ink='#172e3c';purple='#764399';teal='#008C8B'
def label(x,y,t,size=25,c=ink,anchor='mm'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size)
    d.text((x,y),t,fill=c,font=f,anchor=anchor)
def dimension(a,b,y,txt):
    d.line((a,y,b,y),fill=ink,width=2)
    for x,u in ((a,1),(b,-1)):
        d.polygon([(x,y),(x+9*u,y-5),(x+9*u,y+5)],ink)
    label((a+b)/2,y-22,txt,22)
label(60,52,'Split landing forks    /    1.40 mm closed',41,ink,'lm')
label(1430,54,'BENCH REFERENCE     •     mm',22,teal,'rm')
label(60,119,'Front elevation    /    each plate 30.95 × 24.00 × 1.15',26,ink,'lm')
for s in [-1,1]:
    x=lambda m:750+s*m*18
    a,b=sorted((x(.70),x(31.65)))
    d.rectangle([a,252,b,273],purple)
    d.rectangle([min(x(5.05),x(36)),183,max(x(5.05),x(36)),204],outline='#86939C',width=3)
    d.line((x(31.75),223,x(31.75),300),teal,width=3)
    label(x(27.7),320,'Tail witness  |X| 31.75',23,teal)
    label(x(17.4),225,'4.35 inward',21,purple)
dimension(750-5.05*18,750+5.05*18,195,'10.10 open')
label(750,316,'Open outline offset vertically for clarity',21)
d.line((58,365,1442,365),fill='#AEBBC4',width=2)
label(60,409,'Center detail    /    lower beams viewed along Y',26,ink,'lm')
for s in [-1,1]:
    a,b=sorted((750+s*.70*125,750+s*4.6*125))
    d.rectangle((a,494,b,494+1.15*125),purple)
    label((a+b)/2,561,'Z 22.85 to 24.00',24,'white')
dimension(750-.70*125,750+.70*125,485,'1.40')
for x,z in [(-3.5,22.35),(0.,22.65),(3.5,22.35)]:
    a,b=750+x*125,494+(24-z)*125
    d.ellipse((a-18.75,b-18.75,a+18.75,b+18.75),teal)
    label(a,751,f'X {x:+.2f}    Z {z:.2f}',22,teal)
label(750,794,'Optical footprint Ø0.30     •     port Ø1.00     •     empty path only',20)
with (p/'section_270101_1437.png').open('xb')as f:im.save(f,format='PNG')

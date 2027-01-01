"""Count the hardware location of the largest individual impact in each baseline attempt."""
from pathlib import Path
import csv, gzip
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
home=Path(__file__).resolve().parent
def extract(name,arm):
    with gzip.open(next(home.glob(name+'_*.csv.gz')),'rt')as f:
        rows=[r for r in csv.DictReader(f)if r['arm']==arm]
    zones='fixed hopper stair lip back jaw floor wall drum'.split()
    if name=='long':zones=zones[:3]
    locations=Counter()
    for r in rows:
        forces=[(float(r[z+'_peak_N']),z) for z in zones]
        v,z=max(forces)
        assert v>0 and sum(w==v for w,_ in forces)==1
        locations[z]+=1
        if z=='stair':locations[int(float(r[z+'_geom']))]+=1
    return locations
cap=extract('wing','sweepV75')
oil=extract('long','base')
positions=[[126,116,117,118,119,120,121,122,(123,124,125)],[140,127,128,129,130,131,132,133,tuple(range(134,140))]]
def count(data,key):return sum(data[k]for k in key)if type(key)==tuple else data[key]
def hit(data):return sum(data[v]for row in positions for v in row[2:5])
assert hit(cap)==563 and hit(oil)==41
s=2
img=Image.new('RGB',(1460*s,882*s),'#f2f6f6')
d=ImageDraw.Draw(img)
night='#15374b';muted='#436070';green='#00756b';rust='#aa491f'
def label(x,y,t,n=22,c=night,b=False,a='lm'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if b else '')+'.ttf',n*s)
    d.text((x*s,y*s),str(t),font=f,anchor=a,fill=c)
def box(x,y,w,h,col,r=0):
    d.rounded_rectangle((x*s,y*s,(x+w)*s,(y+h)*s),r*s,col)
box(0,0,1460,10,green)
label(50,52,'VITAMIN DISPENSER     /     IMPACT LOCATIONS',18,green,True)
label(48,110,'Where would a softer surface help most?',46,night,True)
label(50,163,'One mark per start, assigned to the largest pill-to-hardware force.  All results are simulated.',24,muted)
box(40,203,875,586,'white',20)
label(68,247,'Thin tablets',30,night,True)
label(68,289,'89 models   /   801 full-cycle starts   /   reference surfaces',21,muted)
label(69,349,'Hopper',19,muted,True)
label(880,349,'Drum',19,muted,True,'rm')
box(157,348,645,2,'#7d9699')
d.polygon([(798*s,343*s),(810*s,349*s),(798*s,355*s)],fill=muted)
for j,row in enumerate(positions):
    y=383+j*88
    label(68,y+36,('Left','Right')[j],19,muted,True)
    for i,k in enumerate(row):
        val=count(cap,k)
        marked=2<=i<=4
        col=green if val>=100 else '#43a994'if marked else '#e8eff0'
        x=147+i*81-10*j
        box(x,y,76,72,col,9)
        label(x+38,y+37,val,25,'white' if val>=100 else night,True,'mm')
box(295,553,246,5,green)
label(68,609,'563 of 801',33,green,True)
label(264,609,'peaked on these six landing teeth.',24,night)
label(68,668,f"{cap['stair']} stair peaks in total.  The jaws led in {cap['jaw']} starts and the hopper in {cap['hopper']}.",21,muted)
label(68,712,'The insert floor led in just two. Coating it would change the pocket fit.',21,muted)
label(68,754,'The map shows counts by stair segment. End pieces are grouped.',18,muted)
box(933,203,487,586,'white',20)
label(961,247,'Large softgel shapes',30,night,True)
label(961,289,'3 sizes   /   135 starts   /   inlet only',21,muted)
for j,(title,name,col)in enumerate([('Hopper wings','hopper',rust),('Walking stairs','stair',green),('Other fixed parts','fixed',muted)]):
    y=354+88*j
    label(962,y,title,21,night,True)
    label(1382,y,oil[name],24,col,True,'rm')
    box(962,y+25,420,16,'#e8eff0',6)
    box(962,y+25,420*oil[name]/135,16,col,6)
label(961,609,'87 of 135',33,rust,True)
label(961,655,'peaked on the hopper wings.',23,night)
label(961,711,'These 25 mm shapes stop at the ramp.',20,muted)
label(961,751,'The narrow drum cannot receive them flat.',20,muted)
box(0,814,1460,68,night)
label(48,848,'The models estimate contact forces. Chipping, softgel leaks, and surface wear still need physical tests.',22,'white')
with (home/'map_270101_1527.png').open('xb')as f:img.resize((1460,882),Image.Resampling.LANCZOS).save(f,format='PNG')


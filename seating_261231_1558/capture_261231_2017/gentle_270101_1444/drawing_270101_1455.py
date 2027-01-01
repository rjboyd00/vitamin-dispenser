"""Exploded drawing using dimensions of the isolated coupon bench. Pilot counts from the ledger."""
from pathlib import Path
import numpy as np,csv,gzip,math
from PIL import Image, ImageDraw, ImageFont
home=Path(__file__).resolve().parent
S=2
im=Image.new('RGB',(1640*S,978*S),'#f5f5ef')
d=ImageDraw.Draw(im)
ink='#172e3f';muted='#455e6c';teal='#087265';orange='#ae4218';line='#cbd4d2'
def text(x,y,t,size=23,c=ink,b=False,anchor='la'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if b else '')+'.ttf',size*S)
    d.text((x*S,y*S),str(t),font=font,fill=c,anchor=anchor)
def rect(x,y,w,h,c,rad=0):d.rounded_rectangle((x*S,y*S,(x+w)*S,(y+h)*S),rad*S,c)
def stroke(pts,c=line,width=2):d.line([(x*S,y*S)for x,y in pts],fill=c,width=width*S)
rect(0,0,1640,10,teal)
text(50,42,'VITAMIN DISPENSER     /     MATERIAL TEST     01',19,teal,True)
text(48,81,'Cushion the impact. Keep the sliding face smooth.',48,ink,True)
text(50,151,'Bench fixture for inert blanks     •     82 × 52 mm     •     Four surface combinations, one holder',25,muted)
rect(38,214,772,713,'#ffffff',20);rect(834,214,768,713,'#ffffff',20)
text(70,242,'Exploded view',31,ink,True)
text(70,291,'The frame holds the edges outside the test area.',21,muted)
def proj(x,y,h):
    return (398+5.66*(x-.55*y),758+5.66*(.24*x+.41*y)-h)
def outline(w,l,h):return [proj(x*w/2,y*l/2,h)for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def layer(w,l,z,t,top,side,hole=None,bolts=False):
    canvas=Image.new('RGBA',im.size,(0,0,0,0));p=ImageDraw.Draw(canvas)
    def poly(pts,col):p.polygon([(int(x*S),int(y*S))for x,y in pts],col)
    lo=outline(w,l,z);hi=outline(w,l,z+t)
    for i in [1,2]:poly([lo[i],lo[i+1],hi[i+1],hi[i]],side)
    poly(hi,top)
    if hole:poly(outline(*hole,z+t),(0,0,0,0))
    if bolts:
        for x in (-35,35):
            for y in (-18,18):
                a,b=proj(x,y,z+t)
                p.ellipse(((a-11)*S,(b-5)*S,(a+11)*S,(b+5)*S),ink)
    im.paste(canvas,mask=canvas.getchannel('A'))
def note(x,y,tx,ty,s,c):
    stroke([(x,y),(tx-10,ty+10)],c,2);rect(x-4,y-4,8,8,c,4)
    text(tx,ty,s,20,c,True)
layer(82,52,0,31,'#9bb0bd','#3b566a',bolts=True)
d.polygon([(x*S,y*S)for x,y in outline(60.6,40.6,31)],'#506b7a')
for x in (-35,35):
    for y in (-18,18):
        for h in range(36,291,12):stroke([proj(x,y,h),proj(x,y,h+5)],'#a3b3b4',1)
layer(60,40,146,14,'#f6b767','#b96424')
layer(60,40,222,3,'#4bb9ac','#0b776e')
layer(82,52,292,17,'#c3d0d7','#587383',(54,34),True)
note(*proj(32,-25,309),594,352,'Retainer',ink)
note(*proj(29,-18,225),666,506,'Sheet',teal)
note(*proj(29,-19,160),666,574,'TPU',orange)
note(*proj(40,-20,30),726,676,'Tray',ink)
text(68,899,'2.2 mm backing + 0.2 mm sheet, or a 2.4 mm bare insert',21,muted,False,'ls')
text(864,242,'What changed in simulation?',31,ink,True)
text(864,291,'Same 216 starts per row across 24 pill models.',21,muted)
with gzip.open(home/'pilot_270101_1446.csv.gz','rt')as f:rows=list(csv.DictReader(f))
text(865,350,'Contact model',19,muted,True)
for x,label in [(1194,'Peak*'),(1320,'Singles'),(1440,'Full passes'),(1554,'Pinches')]:text(x,350,label,19,muted,True,'ma')
for j,(k,title,c)in enumerate([('base','Reference',ink),('mild','Mild cushion',teal),('targeted','Soft, smooth',teal),('grippy','Soft, grippy',orange)]):
    y=397+j*65
    a=[r for r in rows if r['face']==k];assert len(a)==216
    vals=[sum(r[x]=='True'for r in a)for x in ('counted_one','safe_check','pinch_flag')]
    peak=np.median([float(r['any_peak_N'])for r in a])
    stroke([(867,y-14),(1570,y-14)])
    text(865,y,title,23,c,True)
    for x,v in zip([1194,1320,1440,1554],[f'{peak:.2f} N',*vals]):text(x,y,v,23,c,True,'ma')
    rect(1146,y+31,round(93*peak/.6),5,c,2)
text(865,662,'* Median peak force at one simulated contact per start.',20,muted)
text(865,697,'The two soft models differ only in sliding friction.',20,muted)
rect(859,754,716,147,'#eaf3f1',14)
text(880,775,'Why test the sheet separately?',23,teal,True)
text(880,814,'Keeping friction low helped single exits.',21,ink)
text(880,847,'A soft contact still triggered many overlap warnings.',21,ink)
text(48,953,'TPU = thermoplastic polyurethane.  Forces are estimates under assumed contact properties.  No physical wear, fracture, or leak tests have run.',18,muted,False,'ls')
p=home/'sheet_270101_1455.png'
assert not p.exists()
im.resize((1640,978),Image.Resampling.LANCZOS).save(p)

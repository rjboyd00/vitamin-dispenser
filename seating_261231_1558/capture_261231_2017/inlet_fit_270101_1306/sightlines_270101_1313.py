"""Plot the catalog projections and beam coverage directly from the archived audit."""
from shadow_270101_1311 import Catalog,np,model,FAMILIES,ConvexHull,csv,grid,HERE
from PIL import Image,ImageDraw,ImageFont
lib=Catalog()
rows=[r for r in csv.DictReader((HERE/'shadow_270101_1311.csv').open())if r['mode']=='contact' and r['group']!='template']
im=Image.new('RGB',(3200,1920),'#EDF3F4')
d=ImageDraw.Draw(im)
ink='#183646';muted='#516B79';teal='#076E63';stock='#BCE9E1';beam='#A04026';gray='#9FAFBA'
def text(x,y,t,size=18,c=ink,bold=True,anchor='lm'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if bold else '')+'.ttf',size*2)
    d.text((x*2,y*2),t,font=font,fill=c,anchor=anchor)
def card(x,y,x1,y1):d.rounded_rectangle([x*2,y*2,x1*2,y1*2],20,'white')
def rect(x,y,x1,y1,c):d.rectangle([x*2,y*2,x1*2,y1*2],fill=c)
def line(x,y,x1,y1,c=ink,w=3):d.line([x*2,y*2,x1*2,y1*2],fill=c,width=w)
text(32,43,'Two beams cover different blind spots on the landing platform',35)
text(34,90,'Side view along each light path. A filled dot marks a blocked beam. An empty circle marks a beam that misses the tablet.',21,muted,False)
for off,i,group,pos,title in [(25,8859,'Round','start','At the fork entrance'),(810,7192,'Long','end','Against the stop')]:
    card(off,127,off+765,515)
    text(off+23,161,title,23)
    r=lib.rows[i]
    text(off+23,197,f"{r['length_mm']:.2f} mm round in the {FAMILIES[group][1]:.0f} mm insert    /    model {i}",18,muted,False)
    face=-12.375+FAMILIES[group][1]+1.2
    data=lib.vertices(i).astype(float)
    v=data[:,[0,2,1]]*[1,1,-1]
    p=next(r for r in model(data,face)if r['orient_y']==r['orient_z']==1 and r['mode']=='contact'and r['pos']==pos)
    v[:,1]+=p['y']-(v[:,1].min()+v[:,1].max())/2
    v[:,2]+=24-v[:,2].min()-p['sink']
    X=lambda y:off+43+(y+12.675)*36.7
    Z=lambda z:425-(z-24)*36.7
    poly=v[:,1:]
    xy=[(X(y)*2,Z(z)*2)for y,z in poly[ConvexHull(poly).vertices]]
    d.polygon(xy,fill=stock,outline=teal,width=4)
    rect(X(-12),Z(24),X(5.35),Z(22.85),'#755498')
    rect(X(face),Z(29.07),X(5.35),Z(25.45),gray)
    text((X(face)+X(5.35))/2,318,'Stop',16,ink,True,'mm')
    text(X(2.8),Z(23.42),'Fork',16,'white',True,'mm')
    for j,y in enumerate(grid):
        x=X(y);z=Z(25.90)
        hit=p[['near','mid','late'][j]]>0
        color=teal if hit else beam
        text(x,232,'ABC'[j],19,color,True,'mm')
        line(x,245,x,z-12,color,2)
        d.ellipse((2*x-17,2*z-17,2*x+17,2*z+17),fill=color if hit else 'white',outline=color,width=5)
    text(off+24,491,'A and B see this early position. C misses it.'if pos=='start'else'C sees this short tablet at the stop. A and B miss it.',18)
card(25,535,1575,854)
text(48,568,'How many of 72 shapes would interrupt the beam?',23)
text(48,602,'At least 0.25 mm inside the projected outline, including spot radius and a placement allowance. All four flat orientations must pass.',18,muted,False)
text(48,651,'Position along Y',18)
for j,s in enumerate(['Entrance','Center','At stop','Full sampled range']):text(460+290*j,651,s,18,ink,True,'mm')
for k,(name,tag) in enumerate([('A     −10.00 mm','near'),('B       −6.75 mm','mid'),('C       −4.45 mm','late'),('B or C','two')]):
    h=696+k*42
    text(48,h,name,19,teal if k==3 else ink)
    for j,loc in enumerate(['start','center','end','range']):
        vals=[float(r[tag])for r in rows if r['position']==loc]
        assert len(vals)==72
        count=sum(v>=.25 for v in vals)
        x=460+290*j
        rect(x-95,h-8,x+44,h+8,'#E8EEF2')
        rect(x-95,h-8,x-95+139*count/72,h+8,teal if count==72 else '#84A7B5')
        text(x+82,h,str(count),19,ink,True,'rm')
text(33,890,'Both later beams together cover all 72 in this static screen. Their minimum projected margin is 0.405 mm.',22,teal)
text(34,932,'Beam height 25.90 mm. Sample spacing at most 0.1 mm. Motion, yaw, optical transmission, and counting accuracy remain untested here.',18,muted,False)
with (HERE/'sightlines_270101_1313.png').open('xb')as f:im.resize((1600,960),Image.Resampling.LANCZOS).save(f,format='png')

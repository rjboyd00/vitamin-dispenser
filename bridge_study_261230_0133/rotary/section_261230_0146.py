"""Draw the nominal sweep from the actual H22 model settings. Pillow only."""
from pathlib import Path
from datetime import datetime
from PIL import Image,ImageDraw,ImageFont
import math,json,sys
HERE=Path(__file__).resolve().parent
spec=json.loads(next(Path(sys.argv[1]).glob('config*.json')).read_text())
data={c['name']:c for c in spec['configs'] if c['drum']=='H22'}
ink='#123345';slate='#436070';teal='#007A74';amber='#CF621D'
colors=['#159B90','#F29749']
paper='#F8FAF9'
k=2
im=Image.new('RGB',(k*1480,k*872),paper)
d=ImageDraw.Draw(im)
def label(x,y,t,n,color=ink,b=False,anc='lm'):
    try:
        f=ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',n*k,index=0 if b else 5)
    except OSError:
        f=ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf',n*k)
    d.text((k*x,k*y),t,color,font=f,anchor=anc)
def box(a,b,c,e,color):d.rectangle((k*a,k*b,k*c,k*e),fill=color)
def circle(x,y,r,fill,stroke,w=1):
    d.ellipse((k*(x-r),k*(y-r),k*(x+r),k*(y+r)),fill=fill,outline=stroke,width=w*k)
def line(pts,color,width=1):d.line([(p*k,q*k) for p,q in pts],fill=color,width=k*width)
def poly(pts,color):d.polygon([(p*k,q*k) for p,q in pts],fill=color)
box(0,0,1480,108,ink)
label(35,38,'Two rotary agitators at the chute entrance',35,'white',True)
label(36,80,'H22 straight track   /   Shaft parallel to the drum   /   Dimensions in millimeters',19,'#C4DFDF')
label(1445,42,'NOMINAL GEOMETRY',17,'#BEDFDE',True,'rm')
label(1445,79,'No pills or loads shown',18,'#BEDFDE',False,'rm')

for x,t in [(286,'Parked'),(674,'Maximum reach'),(1062,'Along the shaft at peak')]:label(x,149,t,23,ink,True)
for row,key in enumerate(['eccentric','staggered']):
    c=data[key]
    center=301+301*row
    label(35,center-83,'01' if not row else '02',22,teal,True)
    label(35,center-42,'Single lobe' if not row else 'Split lobes',29,ink,True)
    label(35,center+4,'20.30 mm wide' if not row else 'Two at 9.65 mm',19,slate)
    label(35,center+32,'One contact face' if not row else '96° phase offset',19,slate)
    gap=min(c['recess']+c['ecc']*math.cos(l['phase'])-l['radius'] for l in c['lobes'])
    label(35,center+77,f'{gap:.2f} mm recessed',18,teal,True)
    qpeak=math.pi-max(l['phase'] for l in c['lobes'])
    for col,angle in enumerate([0.,qpeak]):
        x=286+col*388
        cx=x+149;cy=center
        s=15.4
        axis_x=c['axle'][0]; axis_z=c['axle'][2]
        slope=(16-c['right'][0][0])/15
        norm=(1+slope*slope)**.5
        nx,nz=1/norm,slope/norm
        def xyz(a,b):return (cx+s*(a-axis_x),cy-s*(b-axis_z))
        box(x,cy-116,x+359,cy+116,'#E5EFF0')
        edge=[xyz(-c['right'][0][0]-slope*max(0,z-37),z) for z in (axis_z-116/s,37,axis_z+116/s)]
        poly([(x,cy+116),*edge,(x,cy-116)],'#BDC9CF')
        for i in range(0,360,10):
            pts=[(cx+6.5*s*math.cos(math.radians(a)),cy-6.5*s*math.sin(math.radians(a))) for a in (i,i+5)]
            line(pts,slate,1)
        for i,l in enumerate(c['lobes']):
            a,b=l['ends'][0],l['ends'][2]
            dx=a*math.cos(angle)+b*math.sin(angle)
            dz=-a*math.sin(angle)+b*math.cos(angle)
            r=l['radius']
            X,Y=cx+s*dx,cy-s*dz
            circle(X,Y,r*s,colors[i],teal if i==0 else amber,2)
            line([(cx,cy),(X,Y)],ink,2)
            circle(X,Y,4,'white',ink,1)
        if row:
            l=c['lobes'][0];a,b=l['ends'][0],l['ends'][2]
            circle(cx+s*(a*math.cos(angle)+b*math.sin(angle)),cy-s*(-a*math.sin(angle)+b*math.cos(angle)),s*l['radius'],None,teal,2)
        circle(cx,cy,s,'#F7FCFB',ink,2)
        line(edge,ink,2)
        label(x+344,cy-91,f'{math.degrees(angle):.0f}°',18,slate,True,'rm')
        label(x+341,cy+91,'Chute',16,slate,False,'rm')
    start=1062; C=start+188; mid=center-24; sc=14
    box(start,center-116,1438,center+116,'#E5EFF0')
    box(start,mid,1438,center+116,'#BDC9CF')
    sy=mid+sc*c['recess']
    box(start+14,sy-sc,1424,sy+sc,slate)
    for i,l in enumerate(c['lobes']):
        a,b=[C+q*sc for q in (l['ends'][1],l['ends'][4])]
        y=mid+sc*(c['recess']+c['ecc']*math.cos(qpeak+l['phase']))
        rr=sc*l['radius']
        d.rounded_rectangle((k*(a-rr),k*(y-rr),k*(b+rr),k*(y+rr)),radius=int(rr*k),fill=colors[i],outline=teal if i==0 else amber,width=2*k)
    line([(start,mid),(1438,mid)],ink,2)
    label(start+16,center-92,'3.70 mm into the chute',17,ink,True)
    if not row:line([(285,450),(1438,450)],'#C4D3D8')
line([(35,755),(1445,755)],'#C4D3D8',2)
label(35,789,'The dark line marks the chute wall. The dashed circle bounds the complete sweep.',20,ink,True)
label(35,829,'The left and center panels look down the shaft. The right panel shows both ends. A real housing needs a guarded opening.',19,slate)
out=HERE/f"sweep_{datetime.now():%y%m%d_%H%M}.png"
im.resize((1480,872),Image.Resampling.LANCZOS).save(out)
print(out)

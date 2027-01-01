"""Scaled front and side projections from the saved block solids and stock machine."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import ConvexHull
import numpy as np
D=Path(__file__).resolve().parent
rows=json.loads((D/'validation_270101_1213.json').read_text())
stock=json.loads((D.parents[1]/'flow/hardware_261231_1614.json').read_text())['stock_fork']
navy='#19384a';gray='#607783';light='#ebf1f3';mint='#0e887a';teal='#09665c';purple='#8356aa'
a=Image.new('RGB',(2900,1900),light)
d=ImageDraw.Draw(a)
def text(x,y,txt,k=17,col=navy,b=True,anchor='lm'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if b else '')+'.ttf',k*2)
    d.text((x*2,y*2),txt,font=f,fill=col,anchor=anchor)
def line(x1,y1,x2,y2,c=navy):
    d.line((x1*2,y1*2,x2*2,y2*2),fill=c,width=3)
text(33,38,'Slide-in stationary throat blocks',32)
text(34,82,'Both blocks shorten the opening above the forks. The same 24.75 mm drum pocket turns beneath them.',21,gray,False)
for j,mid in enumerate([246,725,1204]):
    r=rows[max(0,j-1)]
    d.rounded_rectangle(((mid-226)*2,230,(mid+226)*2,1646),18,fill='white')
    text(mid,147,['Front projection','9 mm round tablet','15 mm triangular tablet'][j],22,anchor='mm')
    text(mid,177,['Looking downstream','Side view    /    Feed moves right','Side view    /    Feed moves right'][j],16,gray,False,'mm')
    scale=6.70
    x=lambda u:mid+scale*u
    y=lambda z:835-scale*z
    def poly(p,col,stroke):
        xy=np.array(p)[:,[0 if not j else 1,2]]
        xy=np.unique(xy,axis=0)
        idx=ConvexHull(xy).vertices
        points=[(round(x(u)*2),round(y(v)*2))for u,v in xy[idx]]
        d.polygon(points,fill=col,outline=stroke,width=2)
    for part in stock:
        i=part['id']
        if (not j and i in [69,70,95,96])or(j and i in [55,56,58,62]):
            pts=np.array(part['vertices']);pts[:,2]=np.maximum(pts[:,2],11);poly(pts,'#d4dfe4',gray)
        if not j and i in [132,133]:
            pts=np.array(part['vertices'])
            pts[:,0]+=3.4 if i==132 else -3.4
            poly(pts,purple,'#483564')
        if j and i==132:poly(part['vertices'],purple,'#483564')
    if not j:
        for item in stock:
            if item['id'] in [121,122,123,124,126,127,128]:
                pts=np.array(item['vertices'])
                pts[:,2]=np.maximum(pts[:,2],11)
                if np.ptp(pts[:,2])>1:poly(pts,'#abbdc6',gray)
    else:
        d.rectangle((x(-14.8)*2,y(22)*2,x(14.8)*2,y(11)*2),fill='#abbdc6',outline=gray,width=3)
        d.rectangle((x(-12.375)*2,y(22)*2,x(12.375)*2,y(12.95)*2),fill='white',outline=gray,width=2)
    for key,verts in r['parts'].items():poly(verts,mint if key in ['core','flare']else teal,'#034e49')
    if not j:
        text(mid,217,'12 mm hook width',16,teal,True,'mm')
        text(mid,627,'9.15',14,'white',True,'mm')
        text(mid,794,'Forks shown closed',17,purple,True,'mm')
    else:
        text(mid,218,'4.60 mm hook opening',16,teal,True,'mm')
        left=x(-12.375);right=x(r['front_y_mm'])
        line(left,y(35),left,y(42));line(right,y(35),right,y(42));line(left,y(37),right,y(37))
        text((left+right)/2,y(32),f"{r['nominal_free_mm']:.2f}",16,navy,True,'mm')
        text(mid,793,f"Blocked length   {r['blocked_depth_mm']:.2f} mm",17,teal,True,'mm')
text(30,855,'Teal   •   printed block',18,teal)
text(317,855,'Purple   •   sliding forks',18,purple)
text(606,855,'Gray   •   stock housing and drum',18,gray)
text(1110,855,'Dimensions in mm',18,navy)
text(30,893,'Moving clearances     0.60 mm above forks     /     3.45 mm above rotating drum     /     0.30 mm horizontal fit each side',19)
text(30,925,'Bench study only. Cutaway views omit obscuring walls. Secure and center the hook externally before testing with inert blanks.',17,gray,False)
a.resize((1450,950),Image.Resampling.LANCZOS).save(D/'sections_270101_1214.png')

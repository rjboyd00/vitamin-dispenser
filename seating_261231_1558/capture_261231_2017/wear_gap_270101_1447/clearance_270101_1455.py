"""Render selected physical distances directly from recorded poses and bounds."""
import csv
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
S=2
im=Image.new('RGB',(1460*S,870*S),'#F8FAF9')
d=ImageDraw.Draw(im)
ink='#173246';gray='#65798C';teal='#00877A';rust='#AC4E23';light='#D6DFE5'
def pt(x,y):return round(x*S),round(y*S)
def label(x,y,s,size=22,color=ink,b=False,anchor='lm'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+('Arial Bold.ttf'if b else 'Arial.ttf'),size*S)
    d.text(pt(x,y),s,anchor=anchor,fill=color,font=font)
def line(x,y,a,b,c=ink,w=2):d.line([pt(x,y),pt(a,b)],c,w*S)
label(46,48,'Where the stairs come closest to the housing',40,ink,True)
label(46,100,'Minimum clearance in millimeters    /    same geometry, two motion checks',24,gray)
def grouped(filename,col):
    with (D/filename).open()as f:rows=list(csv.DictReader(f))
    return {r['interface']:min(float(x[col])for x in rows if x['interface']==r['interface'])for r in rows}
a=grouped('limits_270101_1449.csv','lower_mm')
b=grouped('recorded_bounds_270101_1454.csv','gap_lower_mm')
label(965,146,'Ideal orbit',21,gray,True,'mm')
label(1210,146,'5 flexible replays',21,teal,True,'mm')
for i,(k,name)in enumerate([('outer guide','Outer side guide'),('lip floor','Front lip'),('rear hood incline','Inclined hood'),('rear sill','Rear sill'),('center spine','Spine and bridge')]):
    y=187+46*i
    label(45,y,name,23,ink,True)
    for x,c,v in [(965,gray,a[k]),(1210,teal,b[k])]:
        label(x,y,f'{v:.3f}',23,c,True,'mm')
    line(325,y-5,325+1275*a[k],y-5,gray,7);line(325,y+5,325+1275*b[k],y+5,teal,7)
line(45,414,1410,414,light)
label(45,458,'The 1.022 mm tracking error occurred away from the lip',28,ink,True)
label(45,498,'Y travel (mm)   •   Case 10511   •   seed 206009104   •   right rail   •   6 N/mm link   •   sampled every 15.625 microseconds',22,gray)
p=np.load(D/'rails206009104_270101_1453.npz')['phase_Ly_Lz_Ry_Rz']
y=p[:,3];t=np.arange(len(y))/64000
target=-2.7*np.sin(p[:,0])
z=-1.25*np.cos(p[:,0]-np.deg2rad(115))
e=np.hypot(y-target,p[:,4]-z)
k=int(e.argmax());assert abs(e[k]-1.02241923)<.00001
X=lambda t:155+10900*(t-.4)
Y=lambda r:650-35*r
for v in [-3,-2,-1,0,1,2,3]:
    line(155,Y(v),1245,Y(v),light,1)
    label(136,Y(v),str(v),18,gray,False,'rm')
for v in [.4,.425,.45,.475,.5]:
    label(X(v),781,f'{v:.3f} s',20,gray,False,'mm')
line(155,Y(3.05),1245,Y(3.05),rust,2)
label(1255,Y(3.05),'Lip limit',20,rust,True)
for vals,c in [(target,gray),(y,teal)]:
    d.line([pt(X(t[ix]),Y(vals[ix]))for ix in range(25600,32001,3)],c,3*S)
label(1255,628,'Recorded',20,teal,True)
label(1255,672,'Target',20,gray,True)
line(X(t[k]),Y(y[k]),X(t[k]),Y(target[k]),rust,5)
label(X(t[k])+12,Y(y[k])-22,'Peak error',18,rust,True)
label(45,831,f'At {t[k]:.6f} s the rail was {3.05-y[k]:.3f} mm short of the lip. Its closest approach in this run was {3.05-y.max():.3f} mm.',22,ink)
with (D/'clearance_270101_1455.png').open('xb')as f: im.resize((1460,870),Image.Resampling.LANCZOS).save(f,format='PNG')

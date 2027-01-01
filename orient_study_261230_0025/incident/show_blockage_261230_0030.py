"""Draw nominal sections from the simulation configuration and projected collision meshes."""
from PIL import Image,ImageFont,ImageDraw
from scipy.spatial import ConvexHull
from pathlib import Path
import numpy as np
import math,json
from datetime import datetime
here=Path(__file__).resolve().parent
data=json.loads((here/'contact_trace_261230_0029.json').read_text())
W,H,S=1680,1010,2
white='#FFFFFF';navy='#103345';slate='#455F70';teal='#007568';brown='#AB4411';amber='#EAA03C'
base='#EDF4F4'
img=Image.new('RGB',(W*S,H*S),base)
pen=ImageDraw.Draw(img)
def xy(a):return tuple(round(v*S) for v in a)
def label(x,y,txt,size,fill=navy,b=False,anchor='lm',limit=1600):
 p=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if b else 'Arial.ttf')
 font=ImageFont.truetype(str(p) if p.exists() else 'DejaVuSans.ttf',size*S)
 assert font.getlength(txt)<=limit*S, txt
 pen.text(xy([x,y]),txt,fill=fill,font=font,anchor=anchor)
def box(x,y,r,t,c):pen.rectangle(xy([x,y,r,t]),fill=c)
def edge(a,b,c,w=2):pen.line([xy(a),xy(b)],fill=c,width=w*S)
def poly(pts,c,stroke=None):
 v=[xy(p) for p in pts]
 pen.polygon(v,fill=c)
 if stroke:pen.line(v+[v[0]],fill=stroke,width=S*2)
def circle(x,y,r,c):pen.ellipse(xy((x-r,y-r,x+r,y+r)),fill=c)
def panel(u,way,side=False):
 d=data[way];c=d['config'];s=d['states']['at230'];a=math.radians(s['angle'])
 box(u,145,u+526,872,white)
 title='Offset chute from the side' if side else 'Straight chute' if way=='track' else 'Offset chute'
 X=u+263 if not side else u+266
 scale=11.5
 def proj(x,z):return X+scale*x,770-scale*z
 def draw(points,color,border=None):
  poly([proj(x,z) for x,z in points],color,border)
 if not side:
  for sign,key in [(-1,'left'),(1,'right')]:
   p=c[key]
   a0=math.acos(abs(p[0][0])/22.5)
   arc=[(sign*22.5*math.cos(j),22.5*math.sin(j)) for j in np.linspace(0,a0,52)]
   draw([*arc,*p[1:],(23*sign,52),(23*sign,0)],'#CBDDE0')
  def lip(p):
   x,z=p[-2];u,v=p[-1]
   m=(u-x)/(v-z);b=x-m*z
   top=(-m*b+math.sqrt(484*(m*m+1)-b*b))/(1+m*m)
   return m*top+b,top
  l,r=c['flanks']
  tl,tr=lip(l),lip(r)
  arc=[(22*math.cos(j),22*math.sin(j)) for j in np.linspace(math.atan2(tl[1],tl[0]),math.tau+math.atan2(tr[1],tr[0]),250)]
  q=np.array([*arc,*r[-2::-1],*l[:-1]])
  draw(q@np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]),'#649893','#315F63')
 else:
  y=c['lane']*.5
  for k in (-1,1):
   draw([(k*y,22.6),(k*y,28),(k*15.2,50),(k*19,50),(k*19,22.6)],'#CBDDE0')
  width=c['span']/2
  draw([(-14.8,0),(-14.8,22),(-width,22),(-width,c['seat']/math.cos(a)),(width,c['seat']/math.cos(a)),(width,22),(14.8,22),(14.8,0)],'#649893','#315F63')
 xyz=np.asarray(s['xyz']);R=np.asarray(s['rotation'])
 points=np.asarray(d['body_vertices'])@R.swapaxes(1,2)+xyz[:,None,:]
 for j in [0,1,2]:
  q=points[j][:,[int(side),2]]
  color=teal if j==0 else (brown if j==1 else amber) if way=='ledge' else '#96AAB4'
  draw(q[ConvexHull(q).vertices],color,white)
  if (j==0 or side) and (way=='ledge' or j==0):
   xx,zz=proj(xyz[j,int(side)],xyz[j,2])
   label(xx,zz,str(j),25,navy if j==2 else white,True,'mm')
 box(u,145,u+526,254,white)
 label(u+22,185,title,29,navy,True)
 label(u+22,228,'View along X, projected onto Y and Z' if side else f"Drum rotation     {s['angle']:.1f}°",22,slate)
 box(u,761,u+526,872,white)
 if side:
  label(u+22,790,'Resistance at the stall',25,brown,True)
  label(u+22,834,'ID 1    3.06 N·mm      /      ID 2    8.96 N·mm',22,slate,True,limit=484)
 elif way=='track':
  label(u+22,790,'Capsule 0 exited at 2.063 s',25,teal,True)
  label(u+22,834,'One exit, no sustained force warning',23,slate)
 else:
  label(u+22,790,'The next capsules wedged the rim',25,brown,True,limit=484)
  label(u+22,834,'No exits, 79 ms pinch warning',23,slate)
 # Clip section to the panel. Adjacent panels are redrawn left to right.
 box(u-24,250,u,761,base);box(u+526,250,min(W,u+550),761,base)
for x,k,s in [(28,'track',False),(577,'ledge',False),(1126,'ledge',True)]:
 panel(x,k,s)
box(0,0,W,125,navy)
label(34,41,'The seated capsule was clear. The next two blocked the drum.',40,white,True)
label(34,91,'Beetroot A1 model   /   Matched fill 6104   /   Fixed cradle   /   230 ms after loading   /   Only capsules 0, 1, and 2 shown',24,'#BDDBDF')
for l,r in [(0,28),(554,577),(1103,1126),(1652,W)]:box(l,136,r,874,base)
box(0,872,W,H,base)
label(31,916,'The two followers opposed the full 12 N·mm drive. The seated capsule added just 0.017 N·mm in the forward direction.',25,navy,True)
label(31,966,'Recorded rigid-body projections. The dark and light orange capsules overlap in the front view. Torque values are means over the last 100 ms.',22,slate)
out=here/datetime.now().strftime('blocked_drum_%y%m%d_%H%M.png')
with out.open('xb') as f:img.resize((W,H),Image.Resampling.LANCZOS).save(f,format='PNG')
print(out)

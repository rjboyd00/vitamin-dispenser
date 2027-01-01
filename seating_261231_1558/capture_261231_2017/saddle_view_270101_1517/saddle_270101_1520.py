"""Saddle plate. Orthographic views and a direct section through the imported solids."""
from pathlib import Path
import math,sys,ctypes as ct
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageColor,ImageFilter
from functools import lru_cache
D=Path(__file__).resolve().parent
a=np.load(D/'solids_270101_1518.npz')
lib=ct.CDLL(str(D.parent/'blade_replay_270101_1314'/'facets_270101_1316.dylib'))
lib.paint.argtypes=[ct.c_int]*3+[ct.c_void_p]*2;lib.paint.restype=None
S=2;W=2440;H=1240
navy='#123148';muted='#46667b';teal='#006e69';slate='#8aa3b6'
main=Image.new('RGB',(W*S,H*S),'#f7fafb')
d=ImageDraw.Draw(main)
@lru_cache(None)
def font(px,bold):
 return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',px*S)
def label(x,y,s,size=25,color=navy,bold=True,anchor='lm',draw=d):
 draw.text((x*S,y*S),s,fill=color,anchor=anchor,font=font(size,bold))
def line(points,color=navy,w=2,draw=d):
 draw.line([(S*x,S*y)for x,y in points],fill=color,width=w*S,joint='curve')
def rect(x,y,w,h,c,r=0,draw=d):
 draw.rounded_rectangle((x*S,y*S,S*(x+w),S*(y+h)),fill=c,radius=S*r)
def dot(x,y,color,r=6,draw=d):
 draw.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=color,outline='white',width=2*S)
def unit(v):return np.array(v)/np.linalg.norm(v)
def view(ids,cam,canvas):
 x,y,w,h=canvas
 eye=unit(cam);right=unit(np.cross([0,0,1],eye));down=np.cross(right,eye)
 mat=np.stack([right,down,eye]).T
 coords={i:a['v'+str(i)]@mat for i in ids}
 ref=np.vstack(list(coords.values()))
 mag=.97*min(w/np.ptp(ref[:,0]),h/np.ptp(ref[:,1]))
 center=(ref.min(0)+ref.max(0))*.5
 transform=lambda z:((z-center)*mag+[w/2,h/2,0])*S
 buf=[]
 for i,v in coords.items():
  f=a['t'+str(i)]
  pts=transform(v)
  tri=pts[f]
  n=np.cross(tri[:,2]-tri[:,0],tri[:,1]-tri[:,0])
  n/=np.maximum(1e-12,np.linalg.norm(n,axis=1)[:,None])
  rgb=np.asarray(ImageColor.getrgb({0:slate,1:'#1caaa1',3:'#ffbf4b',4:'#edbc50',5:'#4d6072'}[i]))
  key=np.maximum(0,n@unit([-.58,-.67,.37]))
  side=np.maximum(0,n@unit([.95,.1,.35]))
  gloss=np.maximum(0,n@unit([-.18,-.45,.84]))**24
  light=.52+.52*key+.22*side+.09*n[:,2]
  if i==1:
   world=(n@mat.T)
   slope=(world[:,2]>.90)&(abs(world[:,0])>.29)
   light[slope]+=.15
  colors=np.clip(rgb*light[:,None]+gloss[:,None]*27.,0,255)
  # Preserve boundaries of planar faces, avoid outlining each cylinder triangle.
  nr=np.round(n,2)
  _,u,k=np.unique(nr,axis=0,return_index=True,return_inverse=True)
  tag=np.full(len(n),i*20000)
  if i==1:tag+=k
  if i==0:tag+=(np.abs(n@mat[1])>.99).astype(int)
  tri[:,:,2]*=.21
  buf.append(np.column_stack((tri.reshape(-1,9),colors,tag.reshape(-1))))
 arr=np.ascontiguousarray(np.vstack(buf),np.float32)
 bg=np.full((S*h,S*w,3),255,np.uint8)
 lib.paint(S*w,S*h,len(arr),arr.ctypes.data,bg.ctypes.data)
 main.paste(Image.fromarray(bg),(x*S,y*S))
 return lambda p:(transform(np.array(p)@mat)/S)[:2]+[x,y]
def arrow(x,y,t,draw=d,c=navy):
 for v in (-1,1):
  z=x+v*t/2
  line([(z,y),(z-v*12,y+5)],c,2,draw);line([(z,y),(z-v*12,y-5)],c,2,draw)
 line([(x-t/2,y),(x+t/2,y)],c,2,draw)
def section(x,y):
 w=780;h=612;u=Image.new('RGB',(w*S,h*S),'white');g=ImageDraw.Draw(u)
 sc=58;ox=w/2;oz=420
 P=lambda a,b:(ox+sc*a,oz-sc*(b-17.7))
 for k,c,edge in [('0','#a9bcc9','#657e8f'),('1','#56bdb3','#087166'),('cap','#ffbf47','#b36910')]:
  pts=[P(*v)for v in a['slice_'+k+'_0']]
  g.polygon([(j*S,l*S)for j,l in pts],fill=c);line(pts,edge,2,g)
 for i in np.arange(-5.73,5.73,.35):
  line([P(v,math.sqrt(484-v*v))for v in np.linspace(i,i+.225,6)],navy,2,g)
 for s in (-1,1):
  xx=ox+s*3.385*sc
  line([(xx,67),(xx,P(0,21.28)[1]-5)],'#8198aa',1,g)
  xx=ox+s*1.5*sc
  line([(xx,oz+2),(xx,oz+94)],teal,2,g)
  dot(*P(s*2.7,18.113793),navy,6,g)
 arrow(ox,83,6.77*sc,g)
 label(ox,44,'6.77 mm opening',25,navy,True,'mm',g)
 label(ox,130,'22 mm drum radius',21,muted,False,'mm',g)
 arrow(ox,oz+84,3*sc,g)
 label(ox,oz+119,'3.00 mm flat',24,navy,True,'mm',g)
 label(ox,305,'8178',30,navy,True,'mm',g)
 label(ox,336,'Caplet',22,navy,False,'mm',g)
 main.paste(u,(x*S,y*S))
line([(54,176),(W-54,176)],'#c5d5db',2)
label(54,45,'CAPLET DISPENSER     /     NARROW POCKET     /     DESIGN STUDY',24,teal)
label(51,114,'Raised V insert',62)
label(W-54,71,'17.70 mm',43,navy,True,'rm')
label(W-54,121,'Center floor above the shaft axis',26,muted,False,'rm')
for i,(x,width,title,cap,desc) in enumerate([
 (46,719,'Removable insert','0.65 mm rise on either side','The flat center joins two sloped faces.'),
 (785,766,'Installed in the drum','44 mm drum diameter','The axial bolt retains the insert.'),
 (1571,824,'Across the pocket',f"{float(a['spare']):.2f} mm radial clearance",'Caplet centered flat below the drum edge.')]):
 rect(x,206,width,824,'white',18)
 label(x+32,259,'0'+str(i+1),27,teal)
 label(x+90,258,title,34)
 line([(x+32,911),(x+width-32,911)],'#d9e4e8')
 label(x+32,950,cap,28,teal)
 label(x+32,992,desc,24,muted,False)
l=view([1],[.88,-1.49,.79],(73,305,665,575))
r=view([0,1,3,4,5],[.70,-1.17,1.21],(805,301,726,588))
section(1593,289)
for xy,bp,end,desc in [(r([0,-13.8,8.7]),(959,453),(842,453),'Retaining bolt'), (r([0,-4,17.7]),(1334,357),(1474,357),'Insert')]:
  line([xy,bp,end],navy,2)
  dot(*xy,navy,7)
  label(end[0],end[1]-24,desc,22,navy,True,'lm' if end[0]<1100 else 'rm')

for xy,bp,end,desc in [(l([0,-7.8,17.7]),(206,394),(85,394),'Raised floor'),(l([0,-6,8.70]),(196,836),(85,836),'Bolt hole')]:
  line([xy,bp,end],navy,2)
  dot(*xy,navy,7)
  label(end[0],end[1]-24,desc,22,navy,True,'lm')
rect(0,1067,W,173,navy)
label(55,1115,'Model 8178    /    13.0 × 6.0 × 3.1 mm',31,'white')
label(55,1180,'Section dots mark where the ramps support the caplet. This static view cannot establish reliable feeding or single release.',25,'#d2e4ed',False)
label(W-54,1116,'STATIC FIT    /    SADDLE 177',24,'#8ddbd1',True,'rm')
print('points',l([0,-5,17.7]),l([0,-6,8.70]),r([0,-13.8,8.70]),r([0,-4,17.7]))
out=main.resize((W,H),Image.Resampling.LANCZOS)
if 'test'in sys.argv:print('preview')
else:
 with (D/'saddle_270101_1520.png').open('xb')as f:out.save(f,format='png')

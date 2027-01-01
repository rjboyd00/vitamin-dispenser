"""Vector side projections directly from MuJoCo states in rotor and bottle trials."""
from rotor_261230_0203 import Stand
from shake_261230_0205 import Stand as Hopper
from pathlib import Path
import math, numpy as np, mujoco as mj
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1392 985" width="1392" height="985"><rect width="100%" height="100%" fill="#f5f7f9"/>']
def label(x,y,t,size=17,color='#1a3044'):
    out.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial,sans-serif" font-size="{size}">{t}</text>')
def line(x1,y1,x2,y2,c,w=1,r='butt'):
    out.append(f'<line x1="{x1}" x2="{x2}" y1="{y1}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="{r}"/>')
def snapshot(stand,x,y,s,hopper=False):
    d=stand.data
    def seg(a,b,c,e,col,w=1,r='butt'):
        line(x+s*a,y-s*b,x+s*c,y-s*e,col,s*w,r)
    if hopper:
        for side in [-1,1]:
            seg(4.65*side,84,4.65*side,116,'#9aafc0',1.3)
            seg(4.65*side,116,18.65*side,152,'#9aafc0',1.3)
            seg(18.65*side,152,18.65*side,165,'#9aafc0',1.3)
    else:
        for side in [-1,1]:
            seg(4.65*side,0,4.65*side,98,'#9aafc0',1.3)
        for j in range(48):
            if min(j,48-j)<2 or abs(j-24)<5: continue
            a=j*math.pi/24
            b=-34.2*math.sin(a); h=-36+34.2*math.cos(a)
            seg(b-2.36*math.cos(a),h-2.36*math.sin(a),b+2.36*math.cos(a),h+2.36*math.sin(a),'#b7c6d3',1.4)
        floor,p,a=d.qpos[:3]
        seg(floor-16.5,-.6,floor-5.5,-.6,'#172e44',1.2)
        seg(p-17,23.3,p-6,23.3,'#ae1869',1,'round')
        def point(u,v):
            return u*math.cos(a)-v*math.sin(a), -36+u*math.sin(a)+v*math.cos(a)
        for side in [-1,1]:
            seg(*point(5.65*side,6),*point(5.65*side,32.3),'#2c435b',1.5)
        seg(*point(-6.4,6),*point(6.4,6),'#2c435b',2)
        seg(-23,-80,23,-80,'#9ab0c3',.45)
    mj.mj_forward(stand.model,d)
    for k,c in enumerate(['#de6c23','#168c7d','#5967ba','#a89341']):
        g=d.geom(int(stand.model.body('piece'+str(k)).geomadr[0]))
        v=g.xmat.reshape(3,3)[:,2]*(stand.lengths[k]-stand.widths[k])/2
        a,b=g.xpos-v,g.xpos+v
        if a[2]<-115 or (hopper and min(a[2],b[2])<73): continue
        seg(*a[1:],*b[1:],c,stand.widths[k],'round')
label(28,42,'One radial pocket   /   Three stages of isolation and release',30)
label(28,75,'Seed 0, cycle 1   •   Side projections from contact dynamics   •   Pink rods overlap in this view. Blue line marks the counting plane.',18)
frames=[(0.14,'Fork in'),(.24,'Floor open'),(.34,'Lead seated'),(.60,'Line refilled'),(.75,'Drum turning'),(.90,'Discharge')]
for i,(t,name) in enumerate(frames):
    stand=Stand(0)
    class Draw:
        def writerow(self,row):
            if row[0]==1 and row[1]==t: snapshot(stand,118+i*230,406,2.7)
    next(stand.run('fork',0,Draw()))
    label(35+i*230,114,f'{name}   {t:.2f} s',17)
line(25,705,1367,705,'#c1cfda')
label(32,750,'Why the bottle still fails',24)
stand=Hopper(5)
class Draw:
    def writerow(self,row):
        if row[0]==1 and row[1]==0: snapshot(stand,422,1162,2.65,True)
next(stand.run('guide',5,Draw()))
label(32,790,'Seed 5, gravity only',18)
label(32,820,'Four pieces after settling',18)
label(32,850,'at the top of the tube.',18)
label(32,895,'The loaded line above is',18)
label(32,925,'a separate experiment.',18)
label(575,750,'Why exit counts alone mislead',24)
label(575,790,'When the fork stays out, the next capsule drops into the path of the floor.',18)
label(575,825,'At 0.375 s, its tip extends 5.67 mm below the guide in the seed 0 trial.',18)
label(575,860,'The motor cannot close the floor. The simulated drum still releases one piece.',18)
label(575,909,'Proposed interlock',20,'#ae1869')
label(575,941,'Require the closed switch before turning. Stop on failed closure.',18)
Path('sequence_261230_0205.svg').write_text(''.join(out)+'</svg>')

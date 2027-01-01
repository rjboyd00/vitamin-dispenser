"""Synchronized cutaways from 2 ms samples of the matched MuJoCo trajectories."""
from pathlib import Path
import subprocess, numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
D=Path(__file__).resolve().parent
ink='#19354A';grey='#476574';teal='#0A776E';red='#A64231';gold='#FFB545';sky='#41C3D0';wall='#617B8F'
@lru_cache(None)
def font(n,b=False):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf',n)
def text(x,y,s,n=20,fill=ink,b=False):
    d.text((x,y),s,font=font(n,b),fill=fill,anchor='lm')
def drawbody(v,q,axis,xy,color):
    pts=v@Rotation.from_quat(q[[4,5,6,3]]).as_matrix().T+q[:3]
    pts=pts[:,[axis,2]]
    hull=ConvexHull(pts)
    d.polygon([xy(*pts[i]) for i in hull.vertices],color,ink,2)
def plate(box,col=wall):
    a,b,l,h=box;d.rectangle([xy(a,l),xy(b,h)] if l>h else [xy(a,h),xy(b,l)],col)
def read(fn,k):
    a=np.load(D/fn)
    return a[k],a['vertices']
pa='path_7962_270101_1245.npz'
first=read(pa,'soft');second=read('shift_7962_270101_1247.npz','lifted')
third=read('bare_12717_270101_1250.npz','q');fourth=read('sealed_12717_270101_1250.npz','q')
output=D/'replay_270101_1251.mp4'
p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x800','-r','30','-i','-','-threads','2','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(output)],stdin=subprocess.PIPE)
for stage in range(2):
    begin=2.17 if not stage else .46
    duration=.70 if not stage else .58
    for f in range(222):
        t=begin+min(duration,f*.004)
        image=Image.new('RGB',(1280,800),'#EFF4F4');d=ImageDraw.Draw(image)
        text(40,40,['01    Two ovals leave the drum','02    A teardrop slips below the stairs'][stage],34,ink,True)
        text(40,84,['Oval 7962   /   Pile 3   /   Front cutaway   •   Same start and controller','Teardrop 12717   /   Pile 1   /   Side cutaway   •   Tracing tablet 4'][stage],22,grey)
        text(1050,56,f't = {t:0.3f} s',25,teal,True)
        for j,(path,v) in enumerate([(first,second),(third,fourth)][stage]):
            x=32+616*j
            d.rounded_rectangle((x,120,x+600,698),18,fill='white')
            title=['Centered cup','Pulled 18 mm and lifted 1.5 mm','Earlier fixture without shaft end','Shaft end and lower closure'][2*stage+j]
            text(x+25,155,title,24,ink,True)
            k=int(round(t*500));q=path[k]
            if stage==0:
                xy=lambda u,z:(round(x+230+6.9*u),round(108-6.9*z))
                plate((-26,-7,-31,-24));plate((7,26,-31,-24))
                text(x+25,203,'Outlet',18,grey)
                a=18*j;b=1.5*j
                plate((a-19.6,a+19.6,-61+b,-58+b),teal)
                for side in (-1,1):plate((a+18.8*side-.8,a+18.8*side+.8,-58+b,-35+b))
                for m,color in [(1,gold),(2,sky)]:
                    if q[m,2]>-76:drawbody(v,q[m],0,xy,color)
                msg=['Both ovals stay in the cup.','One stays. The other falls outside.'][j] if t>2.41 else 'Watch the rim under the outlet.'
                text(x+24,651,msg,23,red if j and t>2.41 else teal,True)
            else:
                xy=lambda u,z:(round(x+335+5.15*u),round(316-5.15*z))
                plate((-56,-21.675,-2,1));plate((-19.2,-15.2,-31,18));plate((15.2,19.2,-31,18))
                plate((-24.6,24.6,-61,-58),teal)
                for side in (-1,1):plate((23.8*side-.8,23.8*side+.8,-58,-35))
                if j:
                    plate((-20.7,-19.2,-4,4),red)
                    plate((-23.675,-19.2,-7,-5),teal);plate((-23.675,-21.675,-5,-2),teal)
                drawbody(v,q[4],1,xy,gold)
                text(x+301,200,'Blades hidden',18,grey)
                text(x+25,390,['2.475 mm slot','Lower closure'][j],19,grey,True)
                d.line([(x+164,388),xy(-21,-8)],fill=grey,width=2)
                msg=['Bypasses the drum before it turns.','The tablet stays under the stairs.'][j] if t>.795 else 'Watch the floor beneath the stairs.'
                text(x+24,661,msg,22,red if not j and t>.795 else ink,True)
        text(38,735,'Rigid simulation   •   Projected tablet hulls   •   Simplified surrounding parts   •   0.12× speed',20,grey,True)
        text(38,770,['An unrestrained pull is a fault test. The door and any external catch are omitted.','The shaft alone stopped this replay. The closure covers the gap beyond the shaft.'][stage],20,grey)
        if f==170:image.save(D/(['oval','bypass'][stage]+'_270101_1251.png'))
        p.stdin.write(image.tobytes())
p.stdin.close();assert p.wait()==0

"""Orthographic cutaways of sampled solver poses. Both rows use one clock."""
from pathlib import Path
import sys,gzip,json,subprocess,math,functools
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
from PIL import Image, ImageDraw, ImageFont
D=Path(__file__).resolve().parent
W,H=1600,1032
bg='#f7f7f2';ink='#143447';gray='#486477';teal='#096563';gate='#8348ab';spacer='#dc422b';rim='#146f72'
colors=['#6ac4ae','#4280db','#ffb627','#f586ac','#b4d459']
@functools.lru_cache(None)
def font(h,b):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf',h)
def text(x,y,s,n=18,c=ink,b=True,align='lm'):
    draw.text((x,y),s,fill=c,font=font(n,b),anchor=align)
def points(v):return [tuple(t)for t in v.round().astype('int32').tolist()]
def poly(v,fill,edge=None,width=1):
    pt=points(v);draw.polygon(pt,fill=fill)
    if edge:draw.line(pt+pt[:1],fill=edge,width=width,joint='curve')
def outline(v):
    return v[ConvexHull(v).vertices]
class Rig:
    def __init__(self,run):
        self.run=run
        self.frames=np.array(run['frames'])
        self.parts=[(p['id'],p['body'],p['kind'],np.array(p['xyz']))for p in run['parts']]
        self.sp=run['tag']=='spacer'
        self.cross=np.array(run['cross'])*1000
    def draw(self,ms,y):
        p=self.frames[ms//5]
        rot=Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix()
        rel=lambda b,v:v@rot[b].T+p[b,:3]
        xy=lambda v:np.array([725,y+241])+v[:,[1,2]]*[4.4,-4.4]
        xz=lambda v:np.array([1114,y+241])+v[:,[0,2]]*[4.55,-4.55]
        # Project the true slot extents along Y. Its open mouth sweeps the end view.
        def front(b,v):
            return outline(xz(rel(b,v)))
        def side(b,v):
            return outline(xy(rel(b,v)))
        box=lambda u,v,a,b,j:np.array([[x,y,z]for x in [-j,j]for y in [u,v]for z in [a,b]])
        steel='#cedbe0'
        poly(side(0,box(-14.8,14.8,-22.,22.,0.)),rim)
        for j,b,k,v in self.parts:
            if b==4 and k!=5:poly(front(b,v),rim,rim)
            # Clip taller back wall above the feed.
            elif b==0 and j in (17,18,19,20,21):poly(side(b,np.minimum(v,[99,99,52])),steel,'#94aebb')
            elif b==2:poly(side(b,v),'#247f85',ink)
            elif b==3:poly(side(b,v),None,'#f99450',2)
        mouth=box(-12.375,12.375,14.4,21.24,4.8)
        low=box(-12.375,12.375,12.95,14.4,3.36)
        top=box(-12.375,12.375,21.24,22,.01)
        poly(side(4,np.vstack([mouth,low,top])),'#fafffc','#88d8c8')
        for sign in [-1,1]:
            poly(side(0,box(12.375*sign,14.8*sign,-22.,22.,0.)),'#438c8d')
        # Display stationary walls at the throat and silhouette of both moving jaws.
        for j,b,k,v in self.parts:
            if b in (5,6):poly(front(b,v),gate,'#66388b',2)
            if b==0 and j in [24,25,26,50,51,52]:poly(front(b,v),steel)
        if self.sp:
            for j,b,k,v in self.parts:
                if b==0 and j in [85,86]:
                    assert np.isclose(v[:,1].min(),-2.175,atol=1e-4)
                    poly(side(b,v),spacer,'#ad2918')
                    poly(front(b,v),'#f5beaf','#c4593b')
            text(649,y+25,'FIXED SPACER',15,'#a63424',True,'rm')
            draw.line((658,y+25,705,y+25,724,y+42),fill=spacer,width=2)
            if 1130<=ms<1560:
                text(754,y+222,'1',17,'white',True,'mm')
                text(699,y+222,'2',17,'white',True,'mm')
                draw.line((700,y+202,700,y+176),fill='#ac6906',width=2)
                draw.line((756,y+202,756,y+176),fill='#1761b0',width=2)
        # Mark the spoke opposite the pocket to make short stops visible.
        mark=xz(rel(4,np.array([[0,0,-14],[0,0,-20]])))
        draw.line(points(mark),fill='#9bd5cb',width=4)
        draw.ellipse((1106,y+233,1122,y+249),fill='#094e54',outline='#99d4d5',width=2)
        for axis,center in [(1,725),(0,1114)]:
            yy=y+241+round((4.4 if axis==1 else 4.55)*32)
            for dx in range(-73,73,10):
                draw.line((center+dx,yy,center+dx+5,yy),fill='#647d8d',width=2)
        # Sorted by depth. Tablet IDs stay fixed from the first frame onward.
        for axis,proj in [(1,xy),(0,xz)]:
            for j,b,k,v in sorted(self.parts,key=lambda g:p[g[1],1-axis]):
                if b<7:continue
                pos=p[b,:3]
                if pos[2]<-33 or pos[2]>50:continue
                if axis==0 and (pos[1]<-12.68 or pos[1]>14.):continue
                poly(outline(proj(rel(b,v))),colors[b-7],ink,2)
        a=(math.degrees(math.atan2(rot[4,0,2],rot[4,2,2]))+90)%360-90
        t=int(((self.cross>0)&(self.cross<=ms)).sum())
        gap=10.1+p[6,0]-p[5,0]
        text(1338,y+47,'GATE OPENING',15,gray)
        text(1338,y+83,f'{gap:.2f} mm',30,gate)
        text(1338,y+149,'DRUM ANGLE',15,gray)
        text(1338,y+185,f'{round(a)}°',30,rim)
        text(1338,y+247,'EXITS',15,gray)
        text(1338,y+300,str(t),58,'#a33212' if t>1 else ink)
        if t:text(1338,y+357,'Multiple exits' if t>1 else 'One crossing',19)
def frame(rigs,ms):
    global draw
    im=Image.new('RGB',(W,H),bg);draw=ImageDraw.Draw(im)
    text(38,33,'ROTATING DRUM   /   FIVE 9 mm ROUND TABLETS   /   SIMULATED CUTAWAY',17,teal)
    text(36,80,'What changes when the inlet is shorter?',39)
    text(1538,50,f'{ms/1000:.3f} s',34,ink,True,'rm')
    text(1538,85,'Simulation time',16,gray,False,'rm')
    for x,t in [(42,'CONFIGURATION'),(294,'SIDE   /   FEED TO OUTLET'),(959,'END   /   ALONG SHAFT'),(1338,'READOUT')]:
        text(x,133,t,16,gray)
    for i,rig in enumerate(rigs):
        y=149+405*i
        draw.rounded_rectangle((27,y,1568,y+395),20,fill='#e9f0f2')
        for x in [268,878,1307]:draw.line((x,y+22,x,y+373),fill='#becfd7',width=1)
        text(47,y+57,'Stock'if not i else 'Fixed spacer',28)
        text(47,y+98,'Full inlet' if not i else 'Shorter inlet',19,teal if not i else spacer)
        text(47,y+144,'24.75 mm' if not i else '10.20 mm',26)
        text(47,y+179,'axial span',17,gray,False)
        text(47,y+274,'Rotating pocket',17,gray)
        text(47,y+305,'24.75 mm long',18)
        text(47,y+344,'Unchanged',17,teal)
        rig.draw(ms,y)
    draw.rectangle((0,965,W,H),fill=ink)
    if ms<950:note='Watch the blue tablet at the red spacer. The purple jaws are visible in the end view.'
    elif ms<1130:note='The blue tablet drops first. It can move along the full slot beneath the fixed spacer.'
    elif ms<1560:note='Below, blue (1) slides under the spacer. Gold (2) takes its place in the open end of the slot.'
    elif ms<2200:note='The jaws close after the slot has already taken two tablets. The drum can carry both.'
    elif ms<2585:note='Watch the dashed exit line. The two tablets in the spacer trial cross only 1 millisecond apart.'
    else:note='Both designs released multiple tablets. A shorter inlet left room for two tablets in the rotating slot.'
    text(32,986,note,21,'white')
    text(32,1015,f"Model 2074   /   Same starting pile   /   {rigs[0].run['us']} µs step   /   Time slowed   /   Walls hidden and views projected   /   Counts change with the simulation step.",16,'#c6dee4',False)
    return im
if __name__=='__main__':
    p=D/sys.argv[1]
    with gzip.open(p,'rt')as f:runs=json.load(f)
    rigs=list(map(Rig,runs))
    if len(sys.argv)>2:
        for t in map(int,sys.argv[2:]):frame(rigs,t).save(D/f'view_{t}_270101_1213.png')
    else:
        assert [a.run['summary']['exits'] for a in rigs]==[5,2] and all(a.run['us']==125 and a.run['rep']==0 for a in rigs)
        assert np.isclose(abs(rigs[1].cross[1]-rigs[1].cross[2]),1.)
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25','-i','pipe:0','-an','-vcodec','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'spacer_motion_270101_1213.mp4')],stdin=subprocess.PIPE)
        stamps=[*range(400,900,10),*range(900,1400,5),*range(1400,2300,10),*range(2300,2661,5)]
        for ms in stamps:proc.stdin.write(frame(rigs,ms).tobytes()*{2660:58,1250:35}.get(ms,1))
        proc.stdin.close();assert proc.wait()==0

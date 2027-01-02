"""Synchronized cutaways of two stored rigid-body trajectories at one frame per 10 ms."""
import numpy as np
import ctypes as ct,math,json,subprocess,sys
from functools import lru_cache
from pathlib import Path
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw,ImageFont,ImageColor
D=Path(__file__).resolve().parent
facets=D.parent/'blade_replay_270101_1314'/'facets_270101_1316.cpp'
if not (D/'raster_270101_1614.dylib').exists():
    subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib',str(facets),'-o',str(D/'raster_270101_1614.dylib')],check=True)
lib=ct.CDLL(str(D/'raster_270101_1614.dylib'))
lib.paint.argtypes=[ct.c_int]*3+[ct.c_void_p]*2
lib.paint.restype=None
W,H=1536,960
w,h=716,380
paper='#f8faf9';ink='#15354a';muted='#4a6778';teal='#006f68'
gold='#ffac14';green='#179d95';blue='#3685cf';purple='#9974c0';rust='#b14c21'
@lru_cache(None)
def font(n,b):return ImageFont.truetype('Arial Bold.ttf' if b else 'Arial.ttf',n)
def label(d,x,y,s,n=21,c=ink,b=True,a='lm'):
    f=font(n,b);box=d.textbbox((x,y),s,font=f,anchor=a)
    assert min(box[:2])>=0 and box[2]<=W and box[3]<=H,(s,box)
    d.text((x,y),s,font=f,fill=c,anchor=a)
def ramp(t,lo,hi):return .5-.5*np.cos(np.pi*np.clip((t-lo)/(hi-lo),0,1))
class View:
    def __init__(self,name):
        a=np.load(D/(name+'_270101_1613.npz'))
        self.r=json.loads(str(a['report']));self.pose=a['pose'];self.s=a['states']
        self.slide=name.startswith('slide')
        self.parts=[]
        for key in a.files:
            if not key.startswith('p_'):continue
            _,i,b,j=key.split('_');i,b,j=map(int,(i,b,j))
            # Cut away near rails and the front jaw, along with the housing and rotor caps.
            if j in (75,76,77,103) and self.slide:continue
            v=a[key].copy()
            if b in (5,6):v[:,0]=np.clip(v[:,0],-13.,13.)
            if b==6 and self.slide:continue
            col=gold if b==8 else '#d44166' if b==10 else '#b3a787' if b>=7 else purple if b in (5,6) else green if j in (83,105,106) else '#9aabb6' if j==82 else blue if b==4 else '#5b889a' if b in (2,3) else '#a0b5c0'
            hull=ConvexHull(v)
            self.parts.append((i,b,j,v,hull.simplices,hull.equations[:,:3],np.array(ImageColor.getrgb(col))))
    def render(self,t,scale=2):
        p=self.pose[t];R=Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix()
        q=ramp(t,104,130)
        zoom=ramp(t,124,139) if self.slide else ramp(t,120,149)
        az=-.11 if self.slide else -.11-1.00*q
        elev=.23*(1-q)
        m=15+2*q-11.8*zoom
        y=-16+q*(19 if self.slide else 11)
        z=27.-7*q-22.5*zoom
        cs,sn,ce,se=np.cos(az),np.sin(az),np.cos(elev),np.sin(elev)
        eye=np.array([[-sn,cs,0],[cs*se,sn*se,-ce],[cs*ce,sn*ce,se]])
        def pixel(v):
            uv=(np.asarray(v)-[0,y,z])@eye.T
            uv[:,:2]=(uv[:,:2]*m+[w/2,h/2])*scale
            return uv
        polys=[]
        for i,b,j,v,faces,norm,col in self.parts:
            if not self.slide:
                if b==6 and q<.94:continue
                if j in (75,76,77,103) and q<.94:continue
                if q>.45 and (b in (2,3,7,9,11) or j in (2,3,80)):continue
            vs=pixel(v@R[b].T+p[b,:3])
            if vs[:,0].min()>w*scale or vs[:,1].min()>h*scale or vs[:,0].max()<0 or vs[:,1].max()<0:continue
            if b in (8,10):vs[:,2]+=120.  # Reveal the two tracked bodies through the metalwork.
            n=norm@R[b].T@eye.T;sel=n[:,2]>.00001
            rgb=np.clip(col*(.70+.39*np.maximum(0,n[sel]@[-.34,-.69,.64])[:,None])+.27*np.maximum(0,n[sel]@[-.21,-.32,.9])[:,None]**18*100,0,255)
            polys.append(np.column_stack((vs[faces[sel]].reshape(-1,9),rgb,np.full(len(rgb),i))))
        arr=np.ascontiguousarray(np.vstack(polys),np.float32)
        bg=np.empty((h*scale,w*scale,3),np.uint8);bg[:]=[228,237,241]
        lib.paint(w*scale,h*scale,len(arr),arr.ctypes.data,bg.ctypes.data)
        im=Image.fromarray(bg).resize((w,h),Image.Resampling.LANCZOS)
        d=ImageDraw.Draw(im)
        line=pixel([[0,-4,-32]])[0,1]/scale
        if line<h-9:
            for x in range(12,w-10,16):d.line((x,line,x+7,line),fill='#708c9e',width=2)
            label(d,16,line-18,'Outlet plane',17,muted)
        return im
views=[View('park'),View('slide90')]
assert all(views[0].r[k]==views[1].r[k]for k in ('signals','launch','tick','seed','out_y','out_z'))
def timeline(d,x,y,v,t):
    # Use actual 0.5 ms masks. Each chart has its own time origin at the same scale.
    data={int(s.split('.')[0]):int(s.split('.')[1]) for s in v.r['wave'].split()}
    origin=2480+(240 if v.slide else 1390)
    def xpos(sample):return x+48+6*(sample-origin)
    label(d,x,y,'Optical array  /  0.5 ms per sample',18,muted)
    label(d,x+w,y,('Two pulses   3 + 5 ms' if v.slide else 'One pulse   11 ms'),21,teal if v.slide else rust,True,'rm')
    y+=26
    for i in range(9):
        py=y+(8-i)*6
        d.rectangle((x+48,py,x+648,py+4),fill='#d9e5ea')
        for k,mask in data.items():
            assert 0<=k-origin<100
            if mask & (1<<i): d.rectangle((xpos(k),py,xpos(k)+6,py+4),fill=ink)
    for k in data:d.rectangle((xpos(k),y+60,xpos(k)+6,y+70),fill=teal if v.slide else rust)
    for i in range(0,101,20):
        label(d,x+48+i*6,y+90,'+'+str((origin-2480+i)//2),16,muted,False,'mm')
    label(d,x+688,y+90,'ms',16,muted,False,'mm')
    for idx,c in [(1,'#e6960e'),(3,'#d44166')]:
        k=v.r['crossings'][idx][0]*2000
        px=xpos(k)
        d.line((px,y-6,px,y+74),fill=c,width=3)
        d.ellipse((px-6,y-10,px+6,y+2),fill=c)
    if origin<=t*20<origin+100:
        px=xpos(t*20)
        d.polygon([(px-7,y+75),(px+7,y+75),(px,y+66)],fill=ink)
def frame(t,scale=2):
    im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
    label(d,40,30,'OVERSIZED POCKET CHALLENGE   /   FIVE OVALS   /   7413   /   6.13 × 3.57 × 2.34 mm',17,teal)
    label(d,40,79,'When two tablets look like one',41)
    label(d,1496,32,'3D SIMULATION    /    1/8 SPEED',17,teal,True,'rm')
    label(d,1496,78,f'{(t-124)*10:+,} ms from command',24,ink,True,'rm')
    for j,v in enumerate(views):
        x=40+j*740;r=v.r
        label(d,x,138,['Rotating pocket','Sliding floor'][j],26)
        label(d,x+w,138,['4.2 rad/s target','90 ms opening'][j],20,muted,True,'rm')
        im.paste(v.render(t,scale),(x,164))
        num=sum(0<z[0]<=t*.01 for z in r['crossings'])
        msg='Loading' if t<124 else ('Releasing' if num==0 else 'One exit' if num==1 else 'Two exits')
        label(d,x,574,msg,22,ink)
        result='Waiting for outlet' if num<2 else ('Reset inhibited' if j else 'Single-pulse check passed')
        if num==2 and (t<144 if j else t<199):result='Checking outlet trace'
        label(d,x+w,574,result,21,muted if num<2 else (teal if j else rust),True,'rm')
        timeline(d,x,627,v,t)
    d.line((40,760,1496,760),fill='#ccdbe0',width=2)
    for x,c,s in [(42,gold,'Tablet A'),(212,'#d44166','Tablet B'),(376,ink,'Blocked rays'),(591,'#829bac','Guides')]:
        d.ellipse((x,782,x+17,799),fill=c)
        label(d,x+25,791,s,18,ink)
    label(d,1496,791,'Colored lines mark center crossings. Each plot spans 50 ms.',18,muted,False,'rm')
    msg='Two small tablets reach a pocket sized for a longer caplet. The colored tablets are visible through the walls.' if t<108 else 'The two tablets sit end-to-end in the drum. Both mechanisms receive the same release command.' if t<135 else 'The sliding floor gives two distinct shadows with 23.5 ms of clear light between them.' if t<166 else 'The drum carries both tablets toward the outlet. The optical array can merge overlapping shadows.' if t<196 else 'The drum passes two tablets 3.69 ms apart under one 11 ms shadow. Both mechanisms let two through.'
    label(d,40,846,msg,22)
    label(d,40,897,'This is a deliberately mismatched insert. Changing the physics time step changed the number of exits.',19,muted)
    label(d,40,929,'One recorded simulation per mechanism    /    62.5 µs solver step    /    10 ms between poses    /    Complete optical records below each replay',17,muted,False)
    return im
if __name__=='__main__':
    if 'test'in sys.argv:
        canvas=Image.new('RGB',(1024,1280))
        for i,t in enumerate([80,95,112,128,135,160,182,202]):
            canvas.paste(frame(t,1).resize((512,320)),((i%2)*512,i//2*320))
        canvas.save(D/'inspect_270101_1614.png')
    else:
        with subprocess.Popen(['ffmpeg','-n','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','25','-i','-','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'crossings_270101_1614.mp4')],stdin=subprocess.PIPE)as p:
            for t in range(68,205):
                img=frame(t)
                if t==110:img.save(D/'crossings_270101_1614.png')
                p.stdin.write(img.tobytes()*2)
            p.stdin.write(img.tobytes()*76)
            p.stdin.close();assert p.wait()==0

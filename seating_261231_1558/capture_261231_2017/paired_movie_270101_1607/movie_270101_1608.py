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
if not (D/'raster_270101_1608.dylib').exists():
    subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib',str(facets),'-o',str(D/'raster_270101_1608.dylib')],check=True)
lib=ct.CDLL(str(D/'raster_270101_1608.dylib'))
lib.paint.argtypes=[ct.c_int]*3+[ct.c_void_p]*2
lib.paint.restype=None
W,H=1536,864
w,h=716,468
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
        a=np.load(D/(name+'_270101_1607.npz'))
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
            col=gold if b==7 else purple if b in (5,6) else green if j in (83,105,106) else '#9aabb6' if j==82 else blue if b==4 else '#5b889a' if b in (2,3) else '#a0b5c0'
            hull=ConvexHull(v)
            self.parts.append((i,b,j,v,hull.simplices,hull.equations[:,:3],np.array(ImageColor.getrgb(col))))
    def render(self,t,scale=2):
        p=self.pose[t];R=Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix()
        q=ramp(t,163,199)
        zoom=ramp(t,211,225) if self.slide else ramp(t,205,240)
        az=-.11 if self.slide else -.11-1.46*q
        elev=.23*(1-q)
        m=14.75+1.2*q-9.9*zoom
        y=-16+q*(21 if self.slide else 10)
        z=27.-7*q-21*zoom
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
                if q>.45 and (b in (2,3) or j in (2,3,80)):continue
            vs=pixel(v@R[b].T+p[b,:3])
            if vs[:,0].min()>w*scale or vs[:,1].min()>h*scale or vs[:,0].max()<0 or vs[:,1].max()<0:continue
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
        if self.slide and 171<=t<215:
            tip=pixel([[0,7.5,20.]])[0,:2]/scale
            px,py=map(int,tip)
            d.line((px,py,px+100,py-73),fill=ink,width=2)
            d.ellipse((px-4,py-4,px+4,py+4),fill=ink)
            d.rounded_rectangle((px+40,py-108,px+165,py-71),7,ink)
            label(d,px+102,py-90,'Fixed stop',18,'white',True,'mm')
        if t>=self.r['exit_s']*100:
            d.rounded_rectangle((w-236,h-53,w-15,h-13),8,teal)
            label(d,w-125,h-33,f'{self.r["exit_speed"]/1000:.3f} m/s at exit',20,'white',True,'mm')
        return im
views=[View('park'),View('slide90')]
assert all(views[0].r[k]==views[1].r[k]for k in ('signals','launch','tick','seed','out_y','out_z'))
def frame(t,scale=2):
    im=Image.new('RGB',(W,H),paper); d=ImageDraw.Draw(im)
    label(d,40,31,'CUTAWAY    /    3D SIMULATION    /    MODEL 12541    /    11 × 6 × 3.7 mm',18,teal)
    label(d,40,82,'Two ways to release the same caplet',40)
    label(d,1496,34,'SLOW MOTION    /    1/8 SPEED',17,teal,True,'rm')
    label(d,1496,80,f'{(t-212)*10:+,} ms from command',25,ink,True,'rm')
    for j,v in enumerate(views):
        x=40+j*740; r=v.r
        label(d,x,143,['Rotating pocket','Sliding floor'][j],27)
        label(d,x+w,144,['4.2 rad/s target','90 ms opening'][j],21,muted,True,'rm')
        im.paste(v.render(t,scale),(x,171))
        angle=max(0,v.s[t,4]*180/math.pi);mm=max(0,v.s[t,4])
        text=f'{angle:.0f}° rotation' if j==0 else f'{mm:.1f} mm travel'
        label(d,x,672,text,23,teal)
        output='Awaiting command'if t<212 else ('In transit'if t<r['exit_s']*100 else f'Exit at +{round(r["delay_s"]*1000)} ms')
        label(d,x+w,672,output,22,ink,True,'rm')
    for x,c,s in [(42,gold,'Caplet'),(182,green,'V floor'),(320,blue,'Drum'),(462,purple,'Holdback'),(650,'#9aabb6','Fixed guides')]:
        d.ellipse((x,710,x+17,727),fill=c)
        label(d,x+25,719,s,19,ink)
    label(d,1496,719,'Housing and near walls hidden',19,muted,False,'rm')
    d.line((40,753,1496,753),fill='#d2dfe4',width=2)
    msg='The same starting pose and sensor errors feed both mechanisms.' if t<161 else 'The left camera turns to look along the shaft. The right camera keeps the side view.' if t<207 else 'The green floor pulls to the right under the stop. The drum carries its pocket around the shaft.' if t<229 else 'The right caplet crosses first. The floor waits for the outlet to clear before returning.' if t<263 else 'The slide is closed again. The rotating pocket continues toward the outlet.' if t<287 else 'Both passed this one trial. The slide released sooner, with about twice the exit speed.'
    label(d,40,787,msg,22)
    label(d,40,831,'Single matched start    /    62.5 µs physics step    /    10 ms between recorded poses    /    Separate simulated trajectories',18,muted,False)
    return im
if __name__=='__main__':
    if 'test'in sys.argv:
        canvas=Image.new('RGB',(1024,1152))
        for i,t in enumerate([137,158,208,218,224,251,280,291]):
            canvas.paste(frame(t,1).resize((512,288)),((i%2)*512,i//2*288))
        canvas.save(D/'inspect_270101_1608.png')
    else:
        with subprocess.Popen(['ffmpeg','-n','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','25','-i','-','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'motion_270101_1608.mp4')],stdin=subprocess.PIPE)as p:
            for t in range(124,295):
                img=frame(t)
                if t==218:img.save(D/'motion_270101_1608.png')
                p.stdin.write(img.tobytes()*2)
            p.stdin.write(img.tobytes()*58)
            p.stdin.close();assert p.wait()==0

"""Dimensionally scaled side and plan views of a selected first dwell. Uses sampled data, never tweened poses."""
from pathlib import Path
from datetime import datetime
import argparse,json,math,subprocess
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
F=2
W,H=1600,1040
ink='#102B41'; teal='#00695D'; pale='#E0F2EF'; clay='#A44424'; muted='#536E7F'
sky='#EDF3F6'; edge='#CCDDE5'; sub='#7893A4'; left='#3370B7'; right='#C45445'; amber='#FFC253'; white='#FFFFFF'
@lru_cache(None)
def font(size,b):
    path=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if b else 'Arial.ttf')
    if not path.exists():path=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(path),size*F)
def xy(x,y):return (round(F*x),round(F*y))
class View:
    def __init__(self,data,index,title):
        self.m=m=json.loads(str(data[f'meta{index}']))
        self.samples=data[f'samples{index}']
        self.a=self.samples[:,2:-8].reshape(len(self.samples),-1,6)
        self.t=self.samples[:,0]-self.samples[0,0]
        self.title=title
        c=m['config'];self.lip=-c['lane']/2;self.toe=self.lip-9
        self.half=(c['length']-c['diameter'])/2
        self.rad=c['diameter']/2
        self.ch=m['records'][0]
        self.tid=self.ch['seat'] if self.ch['seat']>=0 else self.ch['lead']
        self.col=clay if self.ch['drops']==0 else teal
        self.s=7.6
        assert abs(self.t[-1]-c['dwell'])<1e-6
        assert np.max(abs(self.samples[:,1]))<.004
        assert self.ch['status']=='complete'
class Comparison:
    def __init__(self,f,titles):
        data=np.load(f)
        self.v=[View(data,j,t) for j,t in enumerate(titles)]
        a,b=self.v
        assert a.m['signature']==b.m['signature'] and a.m['law']==b.m['law']=='low23_quiet'
        assert a.m['config']==b.m['config'] and a.m['us']==b.m['us']
    def text(self,x,y,s,n=19,c=ink,b=False,anchor='lm',limit=1600):
        ff=font(n,b)
        assert ff.getlength(s)/F<=limit,(s,ff.getlength(s)/F,limit)
        self.d.text(xy(x,y),s,fill=c,font=ff,anchor=anchor)
    def line(self,p,c=ink,w=1):
        self.d.line([xy(*q) for q in p],fill=c,width=round(F*w),joint='curve')
    def box(self,x1,y1,x2,y2,c):
        self.d.rectangle((xy(x1,y1),xy(x2,y2)),fill=c)
    def pill(self,v,pose,X,Y,plan,target):
        x,y,z,u,w,k=pose
        h=v.half
        o,a=(x,u) if plan else (z,k)
        ends=[(X(y+i*h*w),Y(o+i*h*a)) for i in (-1,1)]
        for r,col in ((v.rad*v.s+(1.6 if target else .7),'#8A4C06' if target else '#B9CEDB'),(v.rad*v.s,amber if target else '#E7F0F5')):
            self.line(ends,col,2*r)
            for xx,yy in ends:
                self.d.ellipse([xy(xx-r,yy-r),xy(xx+r,yy+r)],fill=col)
        if target:
            self.line(ends,'#AB6515',1.1)
            xx,yy=X(y),Y(o)
            self.d.ellipse([xy(xx-13,yy-13),xy(xx+13,yy+13)],fill=ink)
            self.text(xx,yy,str(v.tid),14,white,True,'mm')
    def panel(self,v,x0,t):
        i=int(np.argmin(abs(v.t-t)))
        m=v.m;g=m['geometry'];e=m['entry'];c=m['config'];ch=v.ch
        curr=v.a[i,v.tid];s=v.s
        r=v.rad;lip=v.lip;toe=v.toe
        X=lambda y:x0+38+s*(y+73.2)
        Z=lambda z:622-s*z
        T=lambda x:744+s*x
        self.box(x0,121,x0+756,957,white)
        for y in range(-70,11,10):
            self.line([(X(y),248),(X(y),598)],sky)
            self.line([(X(y),642),(X(y),851)],sky)
        # The cutaway omits the fixed side walls and shows plan only for the tracked capsule.
        for j,(a,b,cz,u,w,z) in sorted(enumerate(v.a[i]),key=lambda q:q[1][0]):
            if j!=v.tid and cz-v.half*abs(z)-r<49 and cz>0:
                self.pill(v,v.a[i,j],X,Z,False,False)
        self.box(x0,121,x0+756,246,white)
        self.text(x0+21,151,v.title,27,ink,True,limit=714)
        self.text(x0+21,184,f"{m['motion'][0]:g} Hz   •   {m['motion'][1]:g} mm radius   •   Rail lift {e['boost']:+g} mm   •   Ramp drop {e['drop']:g} mm",18,muted,limit=730)
        self.line([(x0+20,205),(x0+736,205)],edge)
        self.text(x0+21,226,'SIDE     /     INNER EDGES',15,teal,True)
        self.text(x0+731,226,'Feed direction  →',17,muted,False,'rm')
        for p in g:
            if p['id'] in (65,66,67):
                a=np.asarray(p['vertices'])
                ys=sorted(set(a[:,1]))
                self.line([(X(y),Z(a[a[:,1]==y,2].min())) for y in ys],sub,4)
        # Flat portion of the transfer, the pocket center section and projections of the inner treads.
        top=[(X(toe),Z(24+e['drop'])),(X(lip),Z(24))]
        self.d.polygon([xy(*p) for p in top+[(X(lip),Z(14)),(X(toe),Z(14))]],fill='#B0CDC9')
        self.line(top,teal,4)
        half=c['span']/2
        self.box(X(-half),Z(c['seat']),X(half),Z(c['seat']-2.5),'#69879B')
        for j in (-1,1):self.line([(X(j*half),Z(c['seat'])),(X(j*half),Z(22))],sub,4)
        self.text(X(0),Z(7),'Pocket',17,muted,True,'mm')
        self.text(X(toe)-12,Z(10),'Fixed ramp',16,teal,True,'rm')
        self.line([(X(toe)-8,Z(10)),(X(toe)+22,Z(14.7))],teal,1.4)
        for k,color in [(2,right),(1,left)]:
            dy,dz=v.samples[i,-8:].reshape(4,2)[k-1]
            end=None
            for p in g:
                if p['move']!=k:continue
                w=p['vertices']
                a,b=[(X(w[z][1]+dy),Z(w[z][2]+dz)) for z in [1,3]]
                if end:self.line([end,a],color,4)
                self.line([a,b],color,4)
                end=b
                yi,yj=sorted([T(w[0][0]),T(w[4][0])])
                self.box(a[0],yi,b[0],yj,'#D9EAFB' if k==1 else '#FCE1DC')
                self.line([(a[0],yi),(b[0],yi),(b[0],yj),(a[0],yj),(a[0],yi)],color,1.4)
        for sign in (-1,1):
            w=abs(c['left'][0][0])
            b=e['bevel'];run=e['run']
            edgepath=[(X(lip),T(sign*(w+b))),(X(lip+run),T(sign*w)),(X(-lip),T(sign*w))]
            self.d.polygon([xy(*p) for p in edgepath+[(X(-lip),T(sign*10)),(X(lip),T(sign*10))]],fill=edge)
            self.line(edgepath,sub,3)
            self.line([(X(toe),T(sign*e['flat'])),(X(lip),T(sign*e['flat']))],teal,2)
            if e['guide']:self.line([(X(toe),T(sign*e['guide'])),edgepath[0]],sub,3)
        self.text(x0+21,626,'TOP     /     TRACKED CAPSULE',15,teal,True)
        self.line([(x0+20,603),(x0+736,603)],edge)
        self.line([(X(-lip),T(-w)),(X(-lip),T(w))],sub,3)
        for y1,y2 in [(263,531),(647,835)]:
            for y in range(y1,y2,10):self.line([(X(lip),y),(X(lip),y+5)],'#528076',1.7)
        self.text(X(lip),626,'Inlet',16,teal,True,'mm')
        self.pill(v,curr,X,Z,False,True)
        self.pill(v,curr,X,T,True,True)
        x,y,z,u,w,k=curr
        early=y+v.half*abs(w)+v.rad-v.lip
        angle=math.degrees(math.atan2(abs(u),abs(w)))
        pitch=math.degrees(math.asin(min(1,abs(k))))
        self.box(x0+22,842,x0+734,886,sky)
        self.text(x0+38,864,f'Nose {early:+.1f} mm from inlet',19,ink,True)
        self.text(x0+718,864,f'Yaw {angle:.1f}°     /     Tilt {pitch:.1f}°',19,ink,False,'rm')
        if t>=v.t[-1]-1e-6:
            label='Fully seated' if ch['seat']>=0 else 'Nose past lip' if ch['overlip']>0 else 'Before lip'
            self.text(x0+23,920,label,21,v.col,True)
            self.text(x0+732,920,f"Exits by turn     {'    '.join(str(r['drops']) for r in m['records'])}",21,v.col,True,'rm')
        else:
            self.text(x0+23,920,f'Following capsule {v.tid} until closure',19,muted,True)
    def frame(self,t):
        im=Image.new('RGB',(W*F,H*F),sky);self.d=ImageDraw.Draw(im)
        self.box(0,0,W,102,ink)
        a,b=self.v
        self.text(32,28,'V STAIRCASE    /    SIMULATED FIRST LOADING WINDOW    /    BOTTLE SHAKER OFF',17,'#91DED2',True)
        self.text(32,68,'From the last step into the drum',34,white,True)
        self.text(1564,31,f"{a.m['config']['length']:.2f} × {a.m['config']['diameter']:.2f} mm   •   {a.m['config']['drum']} insert",20,'#DAEAF1',True,'rm')
        self.text(1564,70,'At closure' if t>=.56 else f'Loading   {t:.3f} / 0.560 s',24,white,True,'rm')
        self.box(0,102,min(W,t*W/.56),107,'#019887')
        for v,x in zip(self.v,[32,812]):self.panel(v,x,t)
        self.text(33,980,f"Selected matched start    /    {a.m['pack']}    /    Seed {a.m['seed']}    /    {a.m['us']:g} µs step    /    Gold identifies the tracked capsule. Gray shows neighboring capsules in side view.",17,ink,True,limit=1534)
        self.text(33,1011,'Cutaway views omit side supports. The dashed line is the inlet plane. Distances are positive inside the drum. Counts refer to the later outlet crossing.',17,muted,limit=1534)
        return im.resize((W,H),Image.Resampling.LANCZOS)
    def save(self,base,video):
        a=self.frame(.56);png=base.with_suffix('.png')
        with png.open('xb') as f:a.save(f,format='PNG')
        if video:
            out=base.with_suffix('.mp4')
            with subprocess.Popen(['ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25','-i','-','-an','-c:v','libx264','-preset','veryfast','-threads','1','-crf','17','-movflags','+faststart','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE) as writer:
                for j in range(113):
                    frame=self.frame(j*.005) if j<112 else a
                    for k in range(2 if j<112 else 75):writer.stdin.write(frame.tobytes())
                writer.stdin.close()
                assert writer.wait()==0
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path);p.add_argument('--video',action='store_true');p.add_argument('--titles',nargs=2,default=['Original staircase','Raised rails, steeper ramp, and lower cover'])
    a=p.parse_args(); out=a.path.parent/('inlet_comparison_'+datetime.now().strftime('%y%m%d_%H%M'))
    Comparison(a.path,a.titles).save(out,a.video);print(out)

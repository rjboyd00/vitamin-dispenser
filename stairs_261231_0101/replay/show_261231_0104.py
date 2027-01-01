"""Orthographic views of traced capsules and two real rail profiles. No interpolated poses."""
from pathlib import Path
from datetime import datetime
from functools import lru_cache
import argparse,json,math,subprocess
import numpy as np
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw,ImageFont
W,H=1600,1136
F=2
ink='#0E2E43';teal='#00695D';mint='#7DDECF';warn='#A24620';slate='#486777'
sky='#EEF4F6';gray='#91AAB8';edge='#CBDCE5';white='#FFFFFF'
blue='#2060AE';red='#C04E37';gold='#FFBD45';outline='#7E490B'
def xy(x,y):return int(round(x*F)),int(round(y*F))
@lru_cache(None)
def face(n,b):
    path=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if b else 'Arial.ttf')
    if not path.is_file():path=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(path),n*F)
def upper_edge(v):
    # Cut along the nearest edge to the middle. At each Y take the upper surface.
    edge=v[np.isclose(abs(v[:,0]),abs(v[:,0]).min())]
    return [(y,max(edge[np.isclose(edge[:,1],y),2])) for y in sorted(set(edge[:,1]))]
class Traced:
    def __init__(self,data,j):
        self.meta=m=json.loads(str(data['meta'+str(j)]));self.profile=m['profile']
        self.pose=p=data['samples'+str(j)];self.track=data['tracks'+str(j)]
        self.t=p[:,0];self.a=p[:,2:-8].reshape(len(p),-1,6)
        self.ch=ch=m['records'][0];self.tid=m['tid'];self.config=c=m['c']
        self.lip=-c['lane']/2;self.toe=self.lip-9
        self.h=(c['length']-c['diameter'])/2;self.r=c['diameter']/2
        self.s=7.6
        self.stationary=[];self.moving=[];self.roof=[];self.drum=[]
        for o in m['geometry']:
            v=np.array(o['vertices'],float)
            if o['move']:self.moving.append((o['move'],v,upper_edge(v)))
            if o['role']=='outrigger':self.stationary.append((v,upper_edge(v)))
            if o['id'] in (65,66,67):
                self.roof.append([(y,min(v[np.isclose(v[:,1],y),2])) for y in sorted(set(v[:,1]))])
            if o['rotor']:
                a=v[:,[0,2]];self.drum.append((v[:,1].min(),v[:,1].max(),a[ConvexHull(a).vertices]))
        hz,ry,rz,ph,_,_,ctl=m['motion']
        self.motion=f"{hz:g} Hz    /    {abs(ry):g} × {abs(rz):g} mm amplitudes    /    {180 if ph==-1 else 0 if ph==1 else ph:g}° phase"
        prof=m['profile']
        self.spec=f"{prof['teeth']} teeth    /    {prof['rise']:g} mm rise    /    {abs(prof['relief']):g} mm relief"
        beta=ctl-1000 if ctl>=1000 else 0
        if self.motion.endswith('° phase'):self.motion=self.motion[:-5]+f'rail offset    /    β = {beta}°'
        if 10<=abs(ctl)<100:self.motion+=f'    /    speed modulation {ctl:+g}%'
        self.dwell=ch['closure_s']-c['dwell']
        self.neck={o['id']:np.asarray(o['vertices']) for o in m['geometry'] if o['id'] in (48,49)}
        self.gap=self.neck[49][:,1].min()-self.neck[48][:,1].max()
        assert abs(self.t[-1]-ch['closure_s'])<1e-6 and ch['status']=='complete'
        self.col=teal if ch['clean'] else warn
    def section(self,th):
        # Rotor prisms are extruded along Y. Every point on a crossing edge at X=0
        # gives one boundary height of the rotating section.
        s=math.sin(th);c=math.cos(th)
        for u,v,h in self.drum:
            xy=h@np.array([[c,-s],[s,c]])
            x,z=xy.T;xn,zn=np.roll(x,-1),np.roll(z,-1)
            crosses=(x>0)!=(xn>0)
            if not crosses.any():continue
            t=x[crosses]/(x[crosses]-xn[crosses])
            z0=z[crosses]+(zn[crosses]-z[crosses])*t
            if z0.max()>11:yield u,v,max(z0.min(),12.8),z0.max()
class View:
    def __init__(self,p,titles,begin):
        data=np.load(p)
        self.arms=[Traced(data,j) for j in range(2)]
        self.titles=titles
        a,b=self.arms
        assert a.meta['signature']==b.meta['signature'] and a.meta['case']==b.meta['case']=='low23_quiet'
        assert a.meta['us']==b.meta['us'] and a.config==b.config
        assert np.array_equal(a.t,b.t)
        self.start=int(np.argmin(abs(a.t-begin)))
        self.t=a.t
        self.stop=len(self.t)-1
        self.first=self.t[self.start]
    def txt(self,x,y,s,n=19,c=ink,b=False,align='lm',lim=1600):
        ff=face(n,b)
        assert ff.getlength(s)/F<=lim,(s,ff.getlength(s)/F,lim)
        self.d.text(xy(x,y),s,font=ff,fill=c,anchor=align)
    def line(self,q,c=ink,w=1):
        self.d.line([xy(*p) for p in q],fill=c,width=round(F*w),joint='curve')
    def box(self,x,y,j,k,c):self.d.rectangle((xy(x,y),xy(j,k)),fill=c)
    def dot(self,x,y,r,c):self.d.ellipse((xy(x-r,y-r),xy(x+r,y+r)),fill=c)
    def pill(self,v,pose,X,Y,plan=False,target=False,scale=None):
        x,y,z,u,w,k=pose
        o,a=(x,u) if plan else (z,k)
        pts=[(X(y+t*v.h*w),Y(o+t*v.h*a)) for t in (-1,1)]
        s=scale or v.s
        for r,col in [(v.r*s+(1.6 if target else .9),outline if target else '#B5CDDB'),(v.r*s,gold if target else '#E2EDF3')]:
            self.line(pts,col,2*r)
            for u0,v0 in pts:self.dot(u0,v0,r,col)
        if target:
            self.line(pts,outline,1.1)
            self.dot(X(y),Y(o),12,ink)
            self.txt(X(y),Y(o),str(v.tid),14,white,True,'mm')
    def bottle(self,v,x0,i):
        # Midplane profile of the original bottle, shown separately at a smaller scale.
        s=2.22
        X=lambda y:x0+637+(58+y)*s
        Z=lambda z:261+(148-z)*s
        self.box(x0+540,241,x0+731,457,sky)
        a=v.a[i]
        for j,pos in sorted(enumerate(a),key=lambda q:q[1][0]):
            if j!=v.tid and pos[2]+v.h*abs(pos[-1])+v.r>67:
                self.pill(v,pos,X,Z,scale=s)
        if a[v.tid,2]+v.h*abs(a[v.tid,-1])+v.r>67:
            self.pill(v,a[v.tid],X,Z,scale=s,target=True)
        for sign,k in [(-1,48),(1,49)]:
            self.line([(X(-58+sign*y),Z(z)) for y,z in [(20,144),(20,116),(14,110),(14,88)]],slate,3)
            vv=v.neck[k];self.box(X(vv[:,1].min()),Z(92),X(vv[:,1].max()),Z(88),ink)
        self.line([(X(-78),Z(144)),(X(-38),Z(144))],slate,3)
        self.txt(x0+636,255,f'Bottle opening {v.gap:.1f} mm',15,slate,True,'mm',lim=190)
        below=np.sum(a[:,2]+v.h*np.abs(a[:,-1])+v.r<88)
        self.txt(x0+636,442,f'Below neck     {below} / {len(a)}',15,slate,True,'mm',lim=190)
    def panel(self,v,x0,title,i):
        m=v.meta;g=m['geometry'];cfg=v.config
        X=lambda y:x0+41+v.s*(y+73.2)
        Z=lambda z:682-v.s*z
        T=lambda x:768+v.s*x
        t=self.t[i];a=v.a[i];tracked=a[v.tid]
        self.box(x0,120,x0+756,1046,white)
        for y in range(-70,11,10):
            self.line([(X(y),229),(X(y),585)],sky)
            self.line([(X(y),645),(X(y),890)],sky)
        # Side cutaway of neighbors. Crop all poses above the diagram, suppress hidden capsule centers.
        for j,pos in sorted(enumerate(a),key=lambda q:q[1][0]):
            if j!=v.tid and pos[2]-v.h*abs(pos[-1])-v.r<56:
                self.pill(v,pos,X,Z)
        self.line([(X(-73.2),Z(57)),(X(-73.2),Z(12.8))],slate,3)
        for path in v.roof:self.line([(X(y),Z(z)) for y,z in path],slate,3.5)
        slope=[(X(v.toe),Z(27.2)),(X(v.lip),Z(24))]
        self.d.polygon([xy(*p) for p in slope+[(X(v.lip),Z(12.8)),(X(v.toe),Z(12.8))]],fill='#B7DAD2')
        self.line(slope,teal,4)
        for l,r,z1,z2 in v.section(v.pose[i,1]):self.box(X(l),Z(z2),X(r),Z(z1),'#7195A6')
        self.txt(X(0),Z(10.5),'Drum',15,slate,True,'mm')
        self.txt(X(v.toe),Z(10.5),'Ramp',15,teal,True,'lm')
        # Top view of fixed ledges, fixed throat and open floor, without neighbors.
        for w,path in v.stationary:
            if w[:,0].max()<0:
                self.line([(X(y),Z(z)) for y,z in path],gray,3)
            self.box(X(w[:,1].min()),T(w[:,0].min()),X(w[:,1].max()),T(w[:,0].max()),'#C7D6DF')
        for s in (-1,1):
            r=abs(cfg['left'][0][0])
            y1,y2=sorted([T(s*r),T(s*16)])
            self.box(X(v.lip),y1,X(-v.lip),y2,'#C7D6DF')
            self.line([(X(v.lip),T(s*r)),(X(-v.lip),T(s*r))],slate,2)
            self.line([(X(v.toe),T(s*1.8)),(X(v.lip),T(s*1.8))],teal,2)
            self.line([(X(-73.2),T(s*16)),(X(-v.lip),T(s*16))],slate,2)
        self.line([(X(-v.lip),T(-r)),(X(-v.lip),T(r))],slate,2)
        self.line([(X(-73.2),T(-16)),(X(-73.2),T(16))],slate,2)
        offsets=v.pose[i,-8:].reshape(4,2)
        for k,col,fill in [(2,red,'#FBE1DA'),(1,blue,'#D9EAFB')]:
            dy,dz=offsets[k-1];path=[]
            for group,w,q in v.moving:
                if k!=group:continue
                path.extend([(X(y+dy),Z(z+dz)) for y,z in q])
                x1,x2=X(w[:,1].min()+dy),X(w[:,1].max()+dy)
                y1,y2=T(w[:,0].min()),T(w[:,0].max())
                self.box(x1,y1,x2,y2,fill)
                rim=sorted(set(w[:,0]))[1]
                self.line([(x1,T(rim)),(x2,T(rim))],white,2.2)
                self.line([(x1,y1),(x2,y1),(x2,y2),(x1,y2),(x1,y1)],col,1.6)
            if path:self.line(path,col,3.6)
        for ya,yb in [(253,570),(646,887)]:
            for yy in range(ya,yb,10):self.line([(X(v.lip),yy),(X(v.lip),yy+5)],teal,1.6)
        self.bottle(v,x0,i)
        self.pill(v,tracked,X,Z,False,True)
        self.pill(v,tracked,X,T,True,True)
        self.box(x0,115,x0+756,239,white)
        self.txt(x0+20,147,title,26,ink,True,lim=350)
        self.txt(x0+733,147,v.spec,17,teal,True,'rm',lim=348)
        self.txt(x0+21,181,v.motion,18,slate,lim=710)
        self.line([(x0+20,201),(x0+736,201)],edge)
        side='SIDE     /     INNER TOOTH EDGES'
        if m['motion'][3]==1:side+='     /     RAILS MOVE TOGETHER'
        self.txt(x0+21,222,side,15,teal,True)
        self.txt(x0+732,222,'Toward drum  →',17,slate,False,'rm')
        self.line([(x0+20,614),(x0+736,614)],edge)
        self.txt(x0+21,631,'TOP     /     TRACKED CAPSULE',15,teal,True)
        self.txt(X(v.lip),631,'Inlet',15,teal,True,'mm')
        u=v.track[i,v.tid]-v.track[self.start,v.tid]
        fwd,back=u[:2];mov,fix=u[2:]*m['us']*.001
        self.box(x0+20,906,x0+736,985,sky)
        self.txt(x0+36,927,f'Forward {fwd:.1f} mm     /     Back {back:.1f} mm',19,ink,True)
        self.txt(x0+718,927,f'Net {fwd-back:+.1f} mm',19,ink,True,'rm')
        self.txt(x0+36,961,f'Rail contact {mov:.0f} ms     /     Fixed ledge {fix:.0f} ms',18,slate)
        ang=math.degrees(math.atan2(abs(tracked[3]),abs(tracked[4])))
        self.txt(x0+718,961,f'Yaw {ang:.1f}°',18,slate,False,'rm')
        ch=v.ch
        if i==self.stop:
            msg='Seated in pocket' if ch['seat']==v.tid else f"Nose {abs(ch['tip']):.1f} mm "+('short of inlet' if ch['tip']<0 else 'past inlet')
            self.txt(x0+21,1015,msg,20,v.col,True,lim=344)
            self.txt(x0+731,1015,"Exits by turn     "+'   '.join(str(r['drops']) for r in m['records']),20,v.col,True,'rm')
        else:
            gap=tracked[1]+v.h*abs(tracked[4])+v.r-v.lip
            self.txt(x0+21,1015,f'Capsule {v.tid}     /     Nose {gap:+.1f} mm relative to inlet',19,slate)
            self.txt(x0+731,1015,'Loading' if self.t[i]>=v.dwell else ('Settling' if self.t[i]<.48 else 'Opening'),19,slate,True,'rm')
    def frame(self,i):
        im=Image.new('RGB',(W*F,H*F),sky);self.d=ImageDraw.Draw(im)
        self.box(0,0,W,99,ink)
        a=self.arms[0]
        self.txt(32,27,'BOTTLE SHAKER OFF    /    MATCHED SIMULATION    /    LARGE INSERT',17,mint,True)
        self.txt(32,67,'Does the capsule advance or slip back?',33,white,True)
        self.txt(1564,29,f"{a.config['length']:.2f} × {a.config['diameter']:.2f} mm     /     {a.meta['pack']}     /     Seed {a.meta['seed']}",19,'#D9E8EE',True,'rm')
        self.txt(1564,66,'First closure' if i==self.stop else f'Elapsed   {self.t[i]-self.first:.3f} s',24,white,True,'rm')
        self.box(0,99,W*(self.t[i]-self.first)/(self.t[-1]-self.first),104,'#08A587')
        for arm,x,title in zip(self.arms,[32,812],self.titles):self.panel(arm,x,title,i)
        for x,col,label in [(38,gold,'Tracked capsule'),(242,blue,'Left rail'),(368,red,'Right rail'),(504,'#9BB1BE','Fixed ledges in top view')]:
            self.dot(x+7,1072,7,col)
            self.txt(x+22,1072,label,17,ink,True)
        self.txt(782,1072,'Center travel and contact time are cumulative during this clip.',17,ink,True)
        self.txt(32,1106,'One matched fill. The revised rails overlap in side view. Only the highlighted capsule clears the neck here. Outlet counts include later motion.',17,slate,False,lim=1530)
        return im.resize((W,H),Image.Resampling.LANCZOS)
    def save(self,p,video):
        end=self.frame(self.stop)
        with p.with_suffix('.png').open('xb') as f:end.save(f,format='PNG')
        if video:
            args=['ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25','-i','-','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(p.with_suffix('.mp4'))]
            with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
                for i in range(self.start,self.stop):proc.stdin.write(self.frame(i).tobytes())
                for _ in range(75):proc.stdin.write(end.tobytes())
                proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':
    q=argparse.ArgumentParser()
    q.add_argument('file',type=Path);q.add_argument('--video',action='store_true')
    q.add_argument('--begin',type=float,default=.25)
    q.add_argument('--labels',nargs=2,default=['Earlier staircase','Candidate staircase'])
    q.add_argument('--prefix',default='staircase')
    a=q.parse_args()
    render=View(a.file,a.labels,a.begin)
    path=a.file.parent/(a.prefix+'_'+datetime.now().strftime('%y%m%d_%H%M'))
    print(path,render.start,render.stop,render.first,render.t[-1])
    render.save(path,a.video)

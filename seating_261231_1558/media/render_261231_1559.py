"""Render solver recordings without changing trajectories. Default speed is real time at 50 fps.

From the study root, run python media/render_261231_1559.py replay --jobs 3
or give a list of trace directories or individual NPZ paths. Existing MP4s are skipped.
"""
from __future__ import annotations
import argparse
import json
import os
from datetime import datetime
from functools import partial
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MEDIA = Path(__file__).resolve().parent
TRACES = MEDIA.parent/'traces'
W, H = 768, 480
LIP = -12.675
AA = cv2.LINE_AA
cv2.setNumThreads(1)
def color(h): return tuple(bytes.fromhex(h)[::-1])
navy, steel, pale, gray, white = map(color, ['103046','496A7B','D5E6EC','A6C0CA','FFFFFF'])
paper, teal, sea, violet, blue = map(color,['F3F8FA','03675C','52E6BD','C42360','1855CA'])
gold, brown, mint, rust, coral = map(color,['FFB233','964300','47E7B8','A6351B','FF956F'])
@lru_cache(None)
def font(size,bold):
    for folder,name in (('/System/Library/Fonts/Supplemental','Arial Bold.ttf' if bold else 'Arial.ttf'),
                        ('/usr/share/fonts/truetype/dejavu','DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')):
        if (p:=Path(folder)/name).is_file(): return ImageFont.truetype(str(p),size)
    raise FileNotFoundError('Install Arial or DejaVu Sans')
def text(draw,x,y,s,size,fg=navy,width=0,bold=True):
    while width and font(size,bold).getlength(s)>width and size>9: size-=1
    if width and font(size,bold).getlength(s)>width: raise ValueError('Label too long: '+s)
    draw.text((x,y),s,font=font(size,bold),fill=fg,anchor='lm')
def px(q): return np.rint(q).astype('int32')
def contour(q): return cv2.convexHull(q.astype('float32')).reshape(-1,2)
def panel(v,pts,face,edge):
    if face: cv2.fillConvexPoly(v,pts,face,AA)
    cv2.polylines(v,[pts],True,edge,1,AA)

class Rotor:
    """Cross section by intersecting the rotating convex pieces with x = 0."""
    def __init__(self,parts,angles):
        cs,sn=np.cos(angles)[:,None],np.sin(angles)[:,None]
        self.pieces=[]
        strips=[[] for _ in angles]
        for part in parts:
            if not part['rotor']: continue
            p=np.asarray(part['vertices'])
            q=contour(p[:,[0,2]])
            yl,yr=p[:,1].min(),p[:,1].max()
            if yl<0<yr: self.pieces.append(q)
            x=cs*q[:,0]+sn*q[:,1]
            z=cs*q[:,1]-sn*q[:,0]
            x1=np.roll(x,1,axis=1)
            a,b=np.nonzero((x<0)!=(x1<0))
            cut=z[a,b]-x[a,b]*(z[a,b-1]-z[a,b])/(x1[a,b]-x[a,b])
            assert len(a)%2==0 and np.all(a[::2]==a[1::2])
            for i,u,v in zip(a[::2],cut[::2],cut[1::2]):
                strips[i].append([[yl,u],[yr,v]])
        self.strips=[np.array(s) for s in strips]

class SideView:
    """Project every body into the side elevation. Foreground colors indicate the turn's tagged bodies."""
    def __init__(self,parts,rotor,trace,frame,origin,scale,diameter):
        self.x,self.y,self.w,self.h=frame
        self.s=scale
        self.base=np.full((self.h,self.w,3),paper,np.uint8)
        self.origin=np.array(origin)
        self.step=np.array([scale,-scale])
        self.lip=round(origin[0]+LIP*scale)
        self.r=int(round(diameter*scale/2))
        self.rails=[[],[]]
        self.wings=[]
        for part in parts:
            p=np.array(part['vertices'])
            k=part['id']
            move=int(part['move'])
            if move in (1,2) and part['role']=='capped_v':
                inner=np.isclose(abs(p[:,0]),min(abs(p[:,0])))
                upper=p[:,2]>min(p[:,2])+1e-5
                edge=p[inner&upper,1:3]
                self.rails[move-1].append(edge[np.argsort(edge[:,0])])
                self.bottom=min(p[:,2])
            elif move in (3,4) or part['role']=='vee_wing':
                self.wings.append((move,contour(p[:,1:3])*self.step+self.origin))
            elif not part['rotor'] and k in (12,13,14,36,37,38,48,49,50,53,54,55,56,57,58,59,62,65,66,67):
                panel(self.base,px(contour(p[:,1:3])*self.step+self.origin),pale,steel)
        self.rails=[np.vstack(path)*self.step+self.origin for path in self.rails]
        # Clip-free subpixel capsule strokes are composed of a thick line with round endpoints.
        self.rotor=[px(s*self.step+self.origin).tolist() for s in rotor.strips]
        self.pills=px(trace.ends*self.step+self.origin).tolist()
        self.motion=trace.motion*self.step
        self.offsets=px(self.motion).tolist()
        self.tops=[px(rail[None,:,:]+self.motion[:,j,None,:]) for j,rail in enumerate(self.rails)]
        self.floor=round(origin[1]-self.bottom*scale)
    def draw(self,im,k,order,colors):
        v=im[self.y:self.y+self.h,self.x:self.x+self.w]
        v[:]=self.base
        for a,b in self.rotor[k]:
            cv2.rectangle(v,a,b,steel,-1)
        for j in (1,0):
            edge=self.tops[j][k]
            z=self.floor+self.offsets[k][j][1]
            if j==1:
                poly=np.vstack((edge,[(edge[-1,0],z),(edge[0,0],z)])).astype('int32')
                cv2.fillPoly(v,[poly],(239,214,184),AA)
            col=violet if j else blue
            cv2.polylines(v,[edge],False,col,2,AA)
            for u,h in (edge[0],edge[-1]):cv2.line(v,(u,h),(u,z),col,1,AA)
        for m,poly in self.wings:
            panel(v,px(poly+self.motion[k,m-1] if m else poly),None,teal)
        d=self.r*2
        for i in order:
            a,b=self.pills[k][i]
            if max(a[0],b[0]) < -self.r or min(a[0],b[0])>self.w+self.r or max(a[1],b[1]) < -self.r:continue
            fill,line=colors.get(i,(gray,steel))
            cv2.line(v,a,b,line,d,AA)
            cv2.line(v,a,b,fill,d-2,AA)
        if self.s>3:
            for y in range(0,self.h,11): cv2.line(v,(self.lip,y),(self.lip,y+5),navy,1,AA)
            cv2.rectangle(v,(5,self.h-25),(143,self.h-1),paper,-1)
            cv2.line(v,(12,self.h-12),(12+int(10*self.s),self.h-12),navy,3)
            for x in [12,12+int(10*self.s)]:cv2.line(v,(x,self.h-17),(x,self.h-7),navy,1)
            cv2.putText(v,'10 mm',(19+int(10*self.s),self.h-7),cv2.FONT_HERSHEY_SIMPLEX,.45,navy,1,AA)

class Recording:
    def __init__(self,path):
        with np.load(path) as data:
            full=data['t']
            self.slide=data['slide'] if 'slide' in data else None
            self.rows,self.parts,self.pack=(json.loads(str(data[key])) for key in ('rows','parts','pack'))
        assert np.isfinite(full).all() and np.allclose(np.diff(full[:,0]),.005,atol=2.5e-6)
        assert abs(full[-1,0]-float(self.rows[-1]['end_s']))<.0051
        assert all(r['signature']==self.pack['signature'] for r in self.rows)
        assert [int(r['turn']) for r in self.rows]==list(range(1,len(self.rows)+1))
        assert full.shape[1]==6*len(self.pack['q'])+10
        indexes=np.unique(np.r_[np.arange(0,len(full),4),len(full)-1])
        self.t=full[indexes]
        if self.slide is not None:
            assert len(self.slide)==len(full) and np.isfinite(self.slide).all()
            self.slide=self.slide[indexes]
        elif any(p['move'] in (5,6) for p in self.parts):raise ValueError('Missing support travel')
        self.motion=self.t[:,-8:].reshape(len(self.t),4,2)
        bodies=self.t[:,2:-8].reshape(len(self.t),-1,6)
        half=.5*(self.pack['length']-self.pack['diameter'])
        self.bodies=bodies
        self.ends=bodies[:,:,None,1:3]+bodies[:,:,None,4:6]*np.array([-half,half])[:,None]
        self.orders=[[int(i) for i in np.argsort(b[:,0]) if b[i,2]>-32] for b in bodies]
        self.exits=(bodies[:,:,2]<=-32).sum(axis=1)
        assert self.exits[-1]==sum(int(r['drops']) for r in self.rows)
        starts=np.array([float(r['start_s']) for r in self.rows])
        self.turns=np.maximum(0,np.searchsorted(starts,self.t[:,0],'right')-1)

class EndView:
    # X-Z plane at the center of the pocket. Sample spheres along the capsule axis and
    # intersect those spheres with y = 0. Their convex hull approximates the cut surface.
    def __init__(self,rec,rotor):
        self.rec=rec
        self.s=5.5
        self.origin=np.array([68,241])
        self.step=np.array([self.s,-self.s])
        self.base=np.full((253,137,3),paper,np.uint8)
        self.rotor=rotor.pieces
        self.support=[]
        for part in rec.parts:
            v=np.array(part['vertices'])
            move=int(part['move'])
            if not (v[:,1].min()<=0<=v[:,1].max()):continue
            q=contour(v[:,[0,2]])*self.step+self.origin
            if part['role'] in ('support_left','support_right'):
                self.support.append((move,q))
            elif part['role'].startswith(('throat_left','throat_right','throat_flare','throat_land','bore_')):
                panel(self.base,px(q),pale,steel)
        self.has_support=bool(self.support)
        r=rec.pack['diameter']/2
        h=rec.pack['length']/2-r
        # Only candidates within one capsule radius of the central plane can intersect it.
        b=rec.bodies
        rows,ids=np.nonzero((np.abs(b[:,:,1])<=r+h*np.abs(b[:,:,4]))&(b[:,:,2]>-10)&(b[:,:,2]<56))
        at=b[rows,ids]
        self.cuts=[{} for _ in range(len(rec.t))]
        u=at[:,None,:3]+at[:,None,3:]*np.linspace(-h,h,21)[None,:,None]
        radii=np.sqrt(np.maximum(0,r*r-u[:,:,1]**2))
        theta=np.arange(24)*np.pi/12
        circle=np.array([np.cos(theta),np.sin(theta)]).T
        for k,i,xyz,rad in zip(rows,ids,u,radii):
            valid=rad>0
            if valid.any():
                points=xyz[valid][:,None,[0,2]]+rad[valid,None,None]*circle
                self.cuts[k][i]=px(contour(points.reshape(-1,2))*self.step+self.origin)
    def draw(self,im,k,order,colors):
        view=im[85:338,201:338]
        view[:]=self.base
        angle=self.rec.t[k,1];c,s=np.cos(angle),np.sin(angle)
        transform=np.array([[c,s],[s,-c]])*self.s
        for q in self.rotor:cv2.fillConvexPoly(view,px(q@transform+self.origin),steel,AA)
        for m,q in self.support:
            dx=(1 if m==5 else -1)*self.rec.slide[k]*self.s if m in (5,6) else 0.
            panel(view,px(q+[dx,0]),violet,navy)
        if self.has_support:
            label=f'Slide {self.rec.slide[k]:.1f} mm' if self.rec.slide is not None else 'Fixed'
            cv2.putText(im,label,(210,381),cv2.FONT_HERSHEY_SIMPLEX,.43,navy,1,AA)
        for i,cut in self.cuts[k].items():
            fc,ec=colors.get(i,(gray,steel))
            panel(view,cut,fc,ec)

class Film:
    def __init__(self,path):
        self.rec=rec=Recording(path)
        self.rotor=Rotor(rec.parts,rec.t[:,1])
        self.views=[SideView(rec.parts,self.rotor,rec,*vp,rec.pack['diameter']) for vp in [
            ((7,85,186,308),(141,251),1.69),((346,85,415,308),(280,298),6.75)]]
        self.slice=EndView(rec,self.rotor)
        self.labels={}
        self.closed=[r['closure_s'] for r in rec.rows]
        self.elapsed=rec.t[:,0]
        self.guarded=np.degrees(rec.t[:,1])-360*rec.turns>=45
        self.back=self.layout()
        self.colors=[]
        for r in rec.rows:
            self.colors.append({int(r['seat']):(gold,brown),int(r['other_n']):(mint,teal)} if r['seat']>=0 else {})
    def layout(self):
        im=Image.new('RGB',(W,H),white)
        d=ImageDraw.Draw(im)
        d.rectangle((0,0,W,55),fill=navy)
        row=self.rec.rows[0];p=self.rec.pack
        title=row['design'].replace('_',' ').capitalize()
        if row['design']=='n8_x25_b115_s1v1_c2_g80_t2':title='Eight teeth / quarter stagger / replay'
        else:title+='    /    Eight teeth, quarter stagger'
        text(d,12,16,title,19,white,610)
        text(d,12,40,f"SIMULATION    /    {p['pill']}     {p['length']:.2f} × {p['diameter']:.2f} mm    /    {len(p['q'])} capsules    /    Seed {p['seed']}",14,sea,610)
        text(d,10,70,'BOTTLE  /  SIDE VIEW',13,navy)
        text(d,206,70,'DRUM  /  END CUT',13,navy)
        text(d,349,70,'DRUM ENTRANCE',13,navy)
        text(d,480,70,'Feed  →',13,steel)
        d.line((626,63,626,68),fill=navy,width=1)
        d.line((626,71,626,76),fill=navy,width=1)
        text(d,634,70,'Lip',13,navy)
        text(d,669,70,'Rails',13,steel)
        d.line((710,70,728,70),fill=blue,width=4)
        d.line((735,70,753,70),fill=violet,width=4)
        text(d,210,353,'Sliding supports' if self.slice.has_support else 'Center section',13,violet if self.slice.has_support else navy)
        if not self.slice.has_support:
            text(d,210,376,'No supports',14,steel)
        return np.asarray(im).copy()
    def footer(self,i,phase):
        r=self.rec.rows[i]
        image=Image.new('RGB',(W,82),navy);d=ImageDraw.Draw(image)
        lead=int(r.get('front_id',r['seat']));other=int(r['other_n'])
        seat=int(r['seat'])
        status = ['Loading','Closing','Turning','Stalled' if r['status']=='stall' else 'Complete'][phase]
        text(d,12,16,f"Turn {i+1} of {r['cycles']}   /   {status}",16,white if status!='Stalled' else coral,210)
        if phase==0:
            text(d,230,16,'Awaiting closure',16,pale)
            text(d,12,44,'The dashed line marks the lip at the entrance to the drum pocket.',15,white)
        elif seat<0:
            text(d,230,16,'No capsule fully seated',16,pale)
            text(d,12,44,'Follower clearance is only scored when one capsule is fully seated at closing.',15,white)
        else:
            flag='Seated' if 'settled_ms' not in r else 'Settled' if r['settled_ms']>=20 else 'Unsettled'
            text(d,230,16,f"{flag} #{lead}  ·  {float(r['seat_deg']):.1f}°",16,gold,195)
            text(d,432,16,f"Next at close  #{other}" if other>=0 else 'No next capsule',16,sea,183)
            g0=r.get('clear0',r['gap0']);gm=r.get('clearmin',r['gapmin']);gd=r['guard_deg']
            metric='Drum bound' if 'clear0' in r else 'Lip gap'
            msg=f"{metric} {g0:+.2f} mm at close" if other>=0 else 'No follower'
            if phase>=2 and other>=0:
                hit='yes' if int(r['other_hit']) else 'no'
                msg+=f"   /   min {gm:+.2f} mm to {gd:.0f}°   /   other contact {hit}"
            if 'settled_ms' in r:
                msg+=f"   /   stable {r['settled_ms']:.1f} ms"
            text(d,12,44,msg,15,white,746)
        note='Positive bound means clear. A negative bound allows contact. Side projections can overlap.' if 'clear0' in r else 'Positive gap = behind lip. The drum is cut away. Capsules can overlap in projection.'
        text(d,12,68,note,14,pale,730,False)
        return np.asarray(image)
    def draw(self,k):
        i=int(self.rec.turns[k])
        im=self.back.copy()
        time_s,angle=self.rec.t[k,:2]
        ended=k==len(self.rec.t)-1
        phase=3 if ended else 0 if time_s<self.closed[i] else 2 if self.guarded[k] else 1
        if (i,phase) not in self.labels:self.labels[i,phase]=self.footer(i,phase)
        im[398:]=self.labels[i,phase]
        cv2.putText(im,f'{time_s:5.2f} s',(641,33),cv2.FONT_HERSHEY_SIMPLEX,.65,white,1,AA)
        cv2.putText(im,f'Out  {self.rec.exits[k]}',(652,421),cv2.FONT_HERSHEY_SIMPLEX,.56,white,1,AA)
        colors=self.colors[i] if phase else {}
        order=sorted(self.rec.orders[k],key=lambda x:x in colors)
        for view in self.views:view.draw(im,k,order,colors)
        self.slice.draw(im,k,order,colors)
        return im

def encode(path,dest,crf=30,preset='veryfast'):
    begin=time.monotonic()
    if dest.exists():return (str(dest),0,0,0)
    film=Film(path)
    dest.parent.mkdir(exist_ok=True,parents=True)
    work=dest.with_suffix(f'.{os.getpid()}.part')
    cmd=['ffmpeg','-loglevel','error','-nostats','-n','-threads','1','-f','rawvideo','-s',f'{W}x{H}','-pixel_format','yuv420p','-r','50','-i','pipe:0','-an','-c:v','libx264','-threads','1','-preset',preset,'-crf',str(crf),'-movflags','+faststart','-f','mp4',str(work)]
    frames=len(film.rec.t)+49
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=2**20) as proc:
            for k in range(len(film.rec.t)):
                yuv=cv2.cvtColor(film.draw(k),cv2.COLOR_BGR2YUV_I420)
                proc.stdin.write(memoryview(yuv))
            for _ in range(49):proc.stdin.write(memoryview(yuv))
            proc.stdin.close()
            if proc.wait():raise RuntimeError(f'Encoder failed on {path}')
        work.rename(dest)
    finally: work.unlink(missing_ok=True)
    return str(dest),frames,dest.stat().st_size,round(time.monotonic()-begin,3)

def render(path,stamp,crf):
    folder=MEDIA/path.parent.relative_to(TRACES)
    old=list(folder.glob(path.stem+'_??????_????.mp4'))
    if old:return (str(old[0]),0,0,0)
    return encode(path,folder/(path.stem+'_'+stamp+'.mp4'),crf)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs',nargs='+')
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--limit',type=int)
    p.add_argument('--stamp',default=datetime.now().strftime('%y%m%d_%H%M'))
    p.add_argument('--crf',type=int,default=30)
    args=p.parse_args()
    datetime.strptime(args.stamp,'%y%m%d_%H%M')
    paths=set()
    for x in args.inputs:
        f=Path(x).resolve()
        if not f.is_relative_to(TRACES):f=(TRACES/x).resolve()
        if not f.is_relative_to(TRACES) or not f.exists():raise SystemExit(f'No trace at {f}')
        paths.update(f.rglob('*.npz') if f.is_dir() else [f])
    paths=sorted(paths)[:args.limit]
    if not paths:raise SystemExit('No recordings')
    start=time.monotonic()
    count=amount=0
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for n,(path,frames,size,elapsed) in enumerate(pool.map(partial(render,stamp=args.stamp,crf=args.crf),paths),1):
            count+=int(frames>0);amount+=size
            print(n,len(paths),Path(path).name,frames,size,elapsed,flush=True)
    print(f'Created {count}, skipped {len(paths)-count}, {amount/1e6:.1f} MB in {time.monotonic()-start:.1f} s')
if __name__=='__main__':main()

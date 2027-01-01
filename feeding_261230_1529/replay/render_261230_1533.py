"""Render a matched feed trial from saved numerical trajectories. No interpolation."""
import argparse, csv, sys, subprocess
from datetime import datetime
from project_261230_1531 import *
HERE=Path(__file__).resolve().parent
W,H=1664,1240
VIEW_Y=162
TOP_Y=788
X=(28,846)
RATE=25

class Experiment:
    def __init__(self,path,mode,focus):
        with np.load(path,allow_pickle=False) as f:
            self.meta=json.loads(str(f[mode+'_meta']))
            self.trace=f[mode+'_path']
        self.focus=focus
        self.pill=self.meta['pill']
        self.c=self.meta['config']
        self.rows=self.meta['rows']
        self.t=self.trace[:,0]
        self.theta=self.trace[:,1]
        self.xyz=self.trace[:,2:-8].reshape(len(self.t),-1,6)
        self.shift=self.trace[:,-8:].reshape(len(self.t),4,2)
        self.end=self.t[-1]
        assert np.allclose(np.diff(self.t),.005)
        assert np.all(np.isfinite(self.trace))
        assert np.allclose(np.linalg.norm(self.xyz[:,:,3:],axis=-1),1,atol=1.e-5)
        self.views=[View(self.meta,top) for top in (False,True)]
        self.lip=self.views[0].lip
        self.turns=[a['closure_s'] for a in self.rows]
        self.events=[]
        for p in range(self.xyz.shape[1]):
            hit=np.flatnonzero(self.xyz[:,p,2]<=-32.)
            if len(hit):self.events.append((float(self.t[hit[0]]),p))
        self.events.sort()
        ids=[a['exited'] for a in self.rows if int(a['drops'])]
        assert [i for _,i in self.events]==ids,(ids,self.events)
        print(mode,self.pill,self.meta['seed'],'closures',self.turns,'exits',self.events)
    def nearest(self,t):
        return min(len(self.t)-1,round(t/.005))
    def metrics(self,i):
        p=self.xyz[i,self.focus]
        yaw=np.degrees(np.arctan2(abs(p[3]),abs(p[4])))
        edge=p[1]+abs(p[4])*self.views[0].half+self.views[0].r
        return self.lip-edge,yaw
    def info(self,j):
        a=self.rows[j]
        i=np.searchsorted(self.t,a['closure_s'],side='right')-1
        return (self.t[i],self.xyz[i,self.focus].round(4),self.metrics(i))

class Movie:
    def __init__(self,path,focus=0):
        self.focus=focus
        self.runs=[Experiment(path,mode,focus) for mode in ('base','steps')]
        a,b=self.runs
        assert np.array_equal(a.xyz[0],b.xyz[0])
        assert a.meta['signature']==b.meta['signature']
        assert a.meta['law']==b.meta['law'] and a.meta['us']==b.meta['us']
        for run in self.runs:print(run.info(0))
        self.stop=min(a.end,b.end)
        self.story=floor(min(a.turns[0],b.turns[0])/.005)*.005
        self.mode='example'
        # The contact overlay and color key are specific to this saved example.
        assert a.pill=='BK1' and a.meta['seed']==120606 and focus==0
        assert b.meta['case']=='free55' and not a.events and [i for t,i in b.events]==[6,7]
        assert all(r['clean'] for r in b.rows)
        self.static_planes={}
        from scipy.spatial import ConvexHull
        for o in a.meta['solids']:
            if o['id'] in (60,61,65):
                self.static_planes[o['id']]=ConvexHull(o['vertices']).equations
    def contacts(self,x,r,i):
        # Face projections for this crosswise hold. Draw only genuine penetrations
        # on triangle interiors, using the solver's two-tip plane test.
        pose=r.xyz[i,self.focus]
        view=r.views[0]
        points=pose[:3]+np.array([[-1.],[1.]])*view.half*pose[3:]
        for index,eq in self.static_planes.items():
            gaps=points@eq[:,:3].T+eq[:,3]
            face=gaps.min(axis=0).argmax()
            for p,g in zip(points,gaps[:,face]):
                if g>=view.r:continue
                q=p-g*eq[face,:3]
                if (q@eq[:,:3].T+eq[:,3]).max()>2e-6:continue
                a=x+round((q[1]-Y0)*SCALE)
                b=VIEW_Y+round((ZMAX-q[2])*SCALE)
                c=TOP_Y+round(TOP_H*.5+q[0]*SCALE)
                color='#872C28' if index==65 else '#1E486F'
                self.ball(a,b,6,color,'white')
                self.ball(a,c,6,color,'white')
    def tag(self,x,y,s,n=18,c=TEXT,style='regular',anchor='lm',limit=None):
        label(self.d,(x,y),s,n,c,style,anchor,limit)
    def ball(self,x,y,r,color,edge=None):
        self.d.ellipse((round(x-r),round(y-r),round(x+r),round(y+r)),fill=color,outline=edge,width=2)
    def orbit(self,x,y,r,i):
        # Draw the two actual offsets in one common y-z coordinate system.
        p=r.shift[:,:2,:]
        radius=np.linalg.norm(p,axis=2).max()
        if radius<1e-5:return
        q=p[:,0,:]
        speed=np.sum(q[1:,0]*q[:-1,1]-q[:-1,0]*q[1:,1])
        d=1 if speed>0 else -1
        for j in range(2):
            u=np.array([x+78*j,y])
            pts=np.array([[cos(a),sin(a)] for a in np.linspace(-.52*d,5.12*d,45)])*21+u
            self.d.line([tuple(p) for p in pts],fill='#A1C8CE',width=3)
            tip=pts[-1]
            v=np.array([-sin(5.12*d),cos(5.12*d)])*d
            n=np.array([-v[1],v[0]])
            self.d.polygon([tuple(tip+v*6),tuple(tip-v*4+n*6),tuple(tip-v*4-n*6)],fill='#A1C8CE')
            a,b=u+[p[i,j,0]*21/radius,-p[i,j,1]*21/radius]
            self.ball(a,b,8,[LEFT,RIGHT][j],'#FFFFFF')
    def ruler(self,x,r):
        y=VIEW_Y+SIDE_H+2
        self.d.line((x,y,x+VWIDTH,y),fill='#CAD9DD',width=1)
        for val in [60,50,40,30,20,10,0]:
            j=x+int(round((r.lip-val-Y0)*SCALE))
            self.d.line((j,y,j,y+7),fill=LINK,width=1)
            t='Lip' if val==0 else str(val)
            self.tag(j,y+23,t,17,ORANGE if not val else LINK,'demi','mm')
        self.tag(x+VWIDTH,y+23,'mm upstream of lip',17,LINK,'regular','rm')
    def panel(self,j,t,hold):
        r=self.runs[j]
        i=r.nearest(t)
        x=X[j]
        row=r.xyz[i]
        shifts=r.shift[i]
        status=sum(t>=et for et,_ in r.events)
        self.tag(x,132,'Fixed downhill groove' if j==0 else 'Five uphill steps with a raised cover',27,DARK,'bold')
        self.tag(x+VWIDTH,132,f'{status} released',21,AQUA if status else LINK,'demi','rm')
        s,b=[a.draw(row,r.theta[i],shifts,r.focus) for a in r.views]
        self.canvas.paste(s,(x,VIEW_Y))
        self.canvas.paste(b,(x,TOP_Y))
        self.ruler(x,r)
        # Plane annotations use the simulator frame, so no moving coordinate is invented.
        lip_x=x+int(round((r.lip-Y0)*SCALE))
        self.tag(lip_x+84,VIEW_Y+31,'Toward drum',18,'#E7F7F6','demi','mm',195)
        u,v=lip_x+149,VIEW_Y+32
        self.d.line((u,v,u+34,v),fill='#E7F7F6',width=2)
        self.d.polygon([(u+34,v),(u+25,v-6),(u+25,v+6)],fill='#E7F7F6')
        if j==0:self.tag(lip_x+102,VIEW_Y+81,'SIDE VIEW',16,'#D1DFEA','demi','mm')
        else:self.tag(lip_x+102,VIEW_Y+165,'SIDE VIEW',16,'#D1DFEA','demi','mm')

        self.tag(x+12,TOP_Y+14,'TOP VIEW',15,DARK,'bold')
        if j==1:
            self.orbit(lip_x+64,VIEW_Y+89,r,i)
            self.tag(lip_x+102,VIEW_Y+136,f"{r.meta['motion'][0]} Hz   ·   {r.meta['motion'][1]} mm radius",16,'#E7F7F6','demi','mm')
        if j==1 and t>1.16:
            self.tag(x+54,VIEW_Y+34,'A new feed order',20,'white','bold')
            self.tag(x+54,VIEW_Y+63,'6 and 7 exit in sequence.',17,'#DBF4F0','demi')
            self.tag(x+54,VIEW_Y+90,'0 stays near the rear.',17,'#DBF4F0','demi')
        if j==0 and t>1.16:
            self.contacts(x,r,i)
            self.tag(x+53,VIEW_Y+475,'Held across the channel',22,DARK,'bold')
            self.ball(x+36,VIEW_Y+504,6,'#1E486F','white')
            self.tag(x+53,VIEW_Y+504,'Both banks support the ends.',18,TEXT,'demi')
            self.ball(x+36,VIEW_Y+531,6,'#872C28','white')
            self.tag(x+53,VIEW_Y+531,'The cover resists forward motion.',18,TEXT,'demi')
 

        distance,yaw=r.metrics(i)
        p=row[self.focus]
        passed=p[2]<=-32.
        self.ball(x+10,1130,9,'#EBA430')
        self.tag(x+31,1130,f'Capsule {self.focus}',19,DARK,'bold')
        if not passed:
            self.tag(x+158,1130,f'{yaw:.1f}° from feed direction',18,TEXT,'demi')
            place='upstream of lip' if distance>=0 else 'past lip'
            self.tag(x+VWIDTH,1130,f'Front edge {abs(distance):.1f} mm {place}',19,DARK,'demi','rm')
        else:
            et=next(e for e,k in r.events if k==self.focus)
            self.tag(x+158,1130,f'Cleared the outlet at {et:.3f} s',18,AQUA,'demi')
    def frame(self,t,hold=False):
        a,b=self.runs
        self.canvas=Image.new('RGB',(W,H),BG)
        self.d=ImageDraw.Draw(self.canvas)
        self.d.rectangle((0,0,W,100),fill=DARK)
        self.tag(28,34,'A crosswise jam and an uphill feed from the same pile',36,'white','bold')
        self.tag(28,76,f"Same {len(a.xyz[0])} capsules   /   {a.pill}   /   {a.c['length']:.2f} × {a.c['diameter']:.2f} mm   /   Seed {a.meta['seed']}   /   {a.meta['us']:g} µs step",19,'#C7DDE1','demi')
        self.tag(W-28,34,'JUST BEFORE FIRST CLOSURE' if hold else 'SIMULATED FEED',18,'#A7EAE1','bold','rm')
        self.tag(W-28,74,f'{t:.3f} s',23,'white','mono','rm')
        self.d.rectangle((0,97,round(W*t/self.stop),100),fill='#41B9AA')
        self.d.line((W//2,117,W//2,1144),fill='#D2E3E5',width=2)
        for j in range(2):self.panel(j,t,hold)
        self.d.line((28,1160,W-28,1160),fill='#C8DADD',width=1)
        for x,color,text in [(28,'#EBA430','Capsule 0'),(181,'#33BFA2','6 and 7'),(313,LEFT,'Left half'),(452,RIGHT,'Right half'),(607,AQUA,'Drum')]:
            self.d.rounded_rectangle((x,1178,x+17,1195),4,fill=color)
            self.tag(x+26,1187,text,17,TEXT,'demi')
        self.tag(W-28,1187,'Side view omits the banks. The top view hides the roof and upper capsules.',17,LINK,'regular','rm')
        self.tag(28,1220,'One selected simulation. Matching colors identify the same capsules.',17,LINK)
        self.tag(W-28,1220,'Angles measured from above. Playback at 0.25×.',17,LINK,'regular','rm')
        return self.canvas
    def write(self,name):
        seq=[(min(t/100,self.stop),1) for t in range(8,round(self.stop*100),1)]
        seq[next(k for k,(t,n) in enumerate(seq) if t>=self.story)]=(self.story,55)
        seq.append((self.stop,45))
        target=name.with_suffix('.mp4')
        poster=name.with_suffix('.png')
        if target.exists() or poster.exists():raise FileExistsError(name)
        self.frame(self.story,True).save(poster)
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(RATE),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for t,reps in seq:
                raw=self.frame(t,t==self.story).tobytes()
                for _ in range(reps):proc.stdin.write(raw)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('encoding error')
        reader=cv2.VideoCapture(str(target),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
        n=0
        while reader.read()[0]:n+=1
        assert n==sum(reps for _,reps in seq),n
        print(target,n,n/RATE)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('--focus',type=int,default=0)
    a=p.parse_args()
    movie=Movie(a.trace,a.focus)
    movie.write(HERE/datetime.now().strftime('uphill_%y%m%d_%H%M'))

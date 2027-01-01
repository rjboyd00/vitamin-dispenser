"""Project archived 10344 poses. Run with the local Isetta Python from the releases folder."""
from film_270101_1143 import text,teal,blue,fixed,steel,ink,paper,gray,purple,Image,ImageDraw
import csv,gzip,json,subprocess
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull

OUT=Path(__file__).resolve().parent
SOURCE=OUT.parents[1]/'restore_270101_1132/guide_270101_0147'
STAMP='270101_1148'
poses=json.loads((SOURCE/'motion_270101_0201.json').read_text())
with gzip.open(SOURCE/'sensitivity_270101_0201.csv.gz','rt')as f:
    score={(r['variant'],float(r['us'])):r for r in csv.DictReader(f) if (r['case'],r['rep'])==('10344','2')}
# Placement(10344, 2, start=2250000000).perturb() in holdout_261231_2036.py.
# Command offsets (mm), then respective phase delays (s). Same mounting for all arms.
offsets=[-0.08590459353482094,-0.07662202717510525,-0.04592082344525157,0.036004653068408055]
delays=[0.0015453490426540009,0.0013293572395433643,0.0009473709494401736,0.001725688552591196]

def box(a,b,c,d):return [(a,c),(b,c),(b,d),(a,d)]
titles={
    'standard':('Flat floor','Reference'),
    'peel':('Beveled floor','0.55 mm bevel'),
    'peel_open':('Wider opening','+0.50 mm per guide'),
    'peel_back':('Longer stop stroke','+0.50 mm at stop'),
    'fine':('Bevel retest','Half the time step')}
class Trial:
    def __init__(self,r):
        self.r=r
        self.key=r['id'] if r['step']==250 else 'fine'
        check=score[r['id'],r['step']]
        self.t=1000*r['exit']
        assert float(check['exit'])==r['exit']
        assert check['stage']==('timeout' if not self.t else 'clean')
        self.points={}
        self.moves={}
        self.masks={}
        vv=np.array(r['v'])
        L=r['L']
        errors=[]
        for ms,pose,floor,a,b,stop,mask in r['frames']:
            if ms<280:continue
            R=np.array(pose[3:]).reshape(3,3)
            assert abs(np.linalg.det(R)-1)<3.e-6
            p=vv@R.T+pose[:3]
            self.points[ms]=p
            self.masks[ms]=int(mask)
            # Use the original prescribed joint position at pose time. Some archived
            # joint columns represent one integration update later than xpos.
            stroke=2. if self.key=='peel_open' else 1.5
            delta=np.array([stroke,stroke,1.3 if self.key=='peel_back' else .8,L+1.05])+offsets
            u=np.clip((ms*.001-.3-np.array(delays))/[.04,.04,.04,.09],0,1)
            move=.5*(1-np.cos(np.pi*u))*delta
            self.moves[ms]=move
            err=abs(move-[a,b,stop,floor])
            errors.append(err)
            assert np.all(err<=.00002+np.pi*delta*(r['step']*1e-6)/np.array([.08,.08,.08,.18]))
        assert list(self.points)==list(range(280,601,2))
        hit=next((ms for ms,p in self.points.items() if p[:,2].max()<-5),None)
        assert (not hit and not self.t) or 0<=hit-self.t<=2.001
        self.meta=dict(variant=r['id'],us=r['step'],result=check['stage'],exit_ms=self.t,
            first_recorded_crossing_ms=hit,sample_count=len(self.points),
            max_joint_timestamp_difference_mm=float(np.max(errors)),mask600=self.masks[600])
    def panel(self,ms,plan):
        img=Image.new('RGB',(360,119),'white')
        d=ImageDraw.Draw(img)
        L,H,W=[self.r[k] for k in ('L','H','W')]
        g=.15
        a,b,stop,floor=self.moves[ms]
        scale=7.15 if plan else 6.66
        ctr=[120,59 if plan else 53]
        def poly(p,color):
            xy=np.array(p)*[scale,scale if plan else -scale]+ctr
            d.polygon([tuple(x) for x in xy.round().astype(int)],fill=color,outline=ink)
        if plan:
            w=W/2+4
            poly(box(-19,-g,-w,w),fixed)
            poly(box(floor,floor+L+1.5,-w,w),blue)
            for sign,wall,stroke in zip([-1,1],self.r['wall'],[a,b]):
                x0,y0,x1,y1=wall
                v=np.array([[y0,x0],[y1,x1]])+[0,sign*stroke]
                norm=np.array([abs(x0-x1),sign*(y1-y0)])
                poly(np.vstack([v,v[::-1]+1.8*norm/np.linalg.norm(norm)]),steel)
                poly(box(-19,-g,sign*W/2,sign*(W/2+1)),fixed)
            poly(box(L+stop,L+stop+1.8,-w,w),steel)
            poly(box(-.6,0,-W/2+g,W/2-g),purple)
        else:
            poly(box(-19,-g,-1.5,0),fixed)
            poly(box(g,L-g,H,H+1),fixed)
            poly(box(-.6,0,g,H+.55+g),purple)
            poly(box(L+stop,L+stop+1.8,g,H+1.2),steel)
            poly([(floor,-1.5),(floor,-self.r['bevel']),(floor+1.4,0),(floor+L+1.5,0),(floor+L+1.5,-1.5)],blue)
            y=ctr[1]+5*scale
            for x in range(2,360,10):d.line((x,y,x+6,y),fill='#b85f39')
        if not plan or not self.t or ms<self.t:
            p=self.points[ms][:,[1,0 if plan else 2]]
            poly(p[ConvexHull(p).vertices],teal)
        return img

cases={a.key:a for a in map(Trial,(p for p in poses if p['mode']=='pocket'))}
assert all(np.array_equal(cases['peel'].points[t],cases[k].points[t])
           for k in ['peel_open','peel_back'] for t in range(280,301,2))
def movie(key):
    names=['standard','peel']+(['peel_open','peel_back']if key=='bevel' else[key])+['fine']
    height=190+126*len(names)
    width=960
    base=Image.new('RGB',(width,height),paper)
    d=ImageDraw.Draw(base)
    d.rectangle((0,0,width,71),fill=ink)
    text(d,19,20,'POCKET RELEASE     /     TRIANGLE 10344     /     MATCHED START     /     0.05× SPEED',14,'#a9d9db')
    text(d,19,47,'Can extra travel free the beveled floor?',24,'white')
    text(d,20,92,'Configuration',16,gray)
    text(d,209,92,'PLAN    /    Side guides and stop',15,gray)
    text(d,579,92,'SIDE    /    Exit line 5 mm below floor',15,gray)
    for j,k in enumerate(names):
        y=109+126*j
        d.rounded_rectangle((12,y,945,y+118),7,fill='white')
        title,desc=titles[k]
        text(d,21,y+21,title,18)
        text(d,21,y+45,desc,15,gray,False)
        text(d,21,y+68,'Step 0.125 ms' if k=='fine' else 'Step 0.250 ms',14,gray,False)
    text(d,19,height-55,'The bevel alone catches this tablet at the coarse step and clears it at the finer step.',18,ink)
    text(d,19,height-27,'Archived 3D poses every 2 ms. Only the leading tablet is shown. The finer step changes the simulated outcome.',15,gray,False)
    def frame(ms):
        img=base.copy()
        d=ImageDraw.Draw(img)
        text(d,821,37,f'{ms} ms',24,'white')
        d.rectangle((0,70,959*(ms-280)/320,73),fill=teal)
        for j,k in enumerate(names):
            case=cases[k]
            y=109+126*j
            for plan,x in ((True,209),(False,579)):
                img.paste(case.panel(ms,plan),(x,y))
            if case.t and ms>=case.t:
                text(d,21,y+95,'Exit '+('%g'%case.t)+' ms',16,teal)
            elif ms>=600:
                text(d,21,y+95,'Still held at 600 ms',16,'#aa451b')
            else:
                text(d,21,y+95,'Gate closed' if ms<300 else 'Releasing',16,gray)
        return img
    out=OUT/f'{key}_{STAMP}.mp4'
    if not out.exists():
        ff=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-s',f'{width}x{height}','-pix_fmt','rgb24','-framerate','25','-i','pipe:0','-an','-c:v','libx264','-crf','16','-threads','2','-filter_threads','1','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
        for ms in range(280,601,2):
            raw=frame(ms).tobytes()
            ff.stdin.write(raw)
        for _ in range(39):ff.stdin.write(raw)
        ff.stdin.close()
        assert ff.wait()==0
    hashes=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(out),'-threads','1','-f','framemd5','-']).decode().splitlines()
    hashes=[x.split(',')[-1] for x in hashes if x and x[0]!='#']
    assert len(hashes)==200 and len(set(hashes))>=161
    return dict(file=out.name,rows=names,frames=len(hashes),fps=25,seconds=8)
if __name__=='__main__':
    report=dict(case=10344,rep=2,seed=2260344002,source='motion_270101_0201.json',outcomes='sensitivity_270101_0201.csv.gz',
         timings='Commanded machine positions synchronized to the recorded pill pose using the archived controller and mounting offsets.',
         comparison=[a.meta for a in cases.values()],videos=[movie(k)for k in ('bevel','peel_open','peel_back')])
    (OUT/f'bevel_checks_{STAMP}.json').write_text(json.dumps(report,indent=2))
    print(report)

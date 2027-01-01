"""Replay a matched pair of teardrops in three shaft-equipped geometries."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'throat_270101_1212'))
import drum_270101_1213 as render
from drum_270101_1213 import outline,points,poly,Image,ImageDraw,Rotation,text,np,json,gzip,subprocess
W,H=1920,1080
navy='#103348';fog='#eef4f5';dark='#173f4b';muted='#456479';green='#027969';steel='#c2d0d8'
pink='#d02061';gold='#ffae24';red='#ac2525';rail='#548393';new='#27ae94'
class View:
    def __init__(self,run):
        self.parts=[(p['id'],p['body'],p['name'],np.array(p['xyz']))for p in run['parts']]
        self.x=np.array(run['frames'])
        self.q=Rotation.from_quat(self.x[:,:,[4,5,6,3]].reshape(-1,4)).as_matrix().reshape(*self.x.shape[:2],3,3)
        self.meta=run['meta']
    def draw(self,k,i):
        d=render.draw
        ox=28+625*i
        idx=min(k,len(self.x)-1);r=self.x[idx];q=self.q[idx]
        cent=np.array([ox+487,532])
        def proj(v):return v[:,[1,2]]*[5.28,-5.28]+cent
        def pin(y,z):return tuple((cent+[5.28*y,-5.28*z]).round().astype(int))
        d.rounded_rectangle((ox,157,ox+608,893),radius=20,fill=fog)
        text(ox+22,197,['1   Open bed','2   Guard below the shaft','3   Guard and center support'][i],28,navy)
        text(ox+22,236,['2.475 mm opening by the shaft','The guard catches the falling tablet','A fixed strip fills most of the stair gap'][i],21,muted,False)
        # Side cutaway. Hide the near wall, show inside tooth edges, and hide rotor cheeks.
        d.rectangle((*pin(-14.8,22),*pin(14.8,-22)),fill=dark)
        for j,b,name,v in self.parts:
            if b==0 and j in (17,18,19,20,21,78,82,83,84,85,91,95,96,108):
                poly(outline(proj(np.minimum(v,[100,100,46]))),steel,'#96adb8')
            if b==0 and j in (111,112,113):poly(outline(proj(v)),new,green,2)
            if name=='stub':poly(outline(proj(v)),dark)
            if b in (2,3):
                a=v[abs(abs(v[:,0])-1.4)<.002]
                if len(a)<4:continue
                a=a@q[b].T+r[b,:3]
                poly(outline(proj(a)),None,'#658ca4' if b==2 else '#be7750',2)
        # The drum never receives a turn command in these runs. Draw its loading slot in axial section.
        if abs(q[4,0,2])>.05:
            for y1,y2,z0,color in [(-12.375,12.375,12.95,'white'),(-12.20,-4.175,12.95,'#70979a'),(-4.175,12.375,12.95,'#70979a')]:
                top=22 if color=='white'else 18.46 if y1<-5 else 21.8
                vs=np.array([[x,y,z]for x in [-3.3,3.3]for y in [y1,y2]for z in (z0,top)])
                poly(outline(proj(vs@q[4].T+r[4,:3])),color)
        else:
            d.rectangle((*pin(-12.375,22),*pin(12.375,12.95)),fill='white')
            d.rectangle((*pin(-12.20,18.46),*pin(12.375,12.95)),fill='#70979a')
            d.rectangle((*pin(-4.175,21.8),*pin(12.375,12.95)),fill='#70979a')
        for y in np.arange(-84,20,2.4):
            d.line([*pin(y,-32),*pin(y+1.3,-32)],'#c2666e',2)
        text(ox+22,682,'Full-width detector',16,red,False)
        for j,b,name,v in self.parts:
            if b not in (7,8):continue
            trail=proj(self.x[max(0,idx-24):idx+1,b,:3])
            clip=(trail[:,1]>254)&(trail[:,1]<716)
            if clip.sum()>=2:d.line(points(trail[clip]),fill='#dc89a8'if b==8 else '#e5b464',width=3)
            if r[b,2]>48 or r[b,2]<-36:continue
            poly(outline(proj(v@q[b].T+r[b,:3])),pink if b==8 else gold,'#761038'if b==8 else '#8a4d01',2)
        # Orthogonal enlarged gap section, drawn at the exact specified dimensions.
        d.line((ox+19,729,ox+588,729),'#c4d6dd',2)
        text(ox+23,762,'ACROSS THE STAIRS',16,muted)
        x=ox+130
        for sg in (-1,1):
            left,right=sorted([x+sg*28,x+sg*105])
            d.rectangle((left,791,right,849),fill=rail if sg<0 else '#bd754e')
        if i==2:d.rectangle((x-20,797,x+20,849),fill=new)
        text(ox+24,871,'0.4 mm each side' if i==2 else '2.8 mm open gap',16,navy)
        if i<2:
            label='Under the stairs' if k>=26 else 'Feeding'
            if k>=172:label=['One escaped','Both trapped'][i]
        else:label='Above the stairs' if k<132 else 'Turn withheld' if k>=160 else 'At the drum'
        text(ox+263,797,label,24,red if i<2 and k>=26 else green)
        text(ox+263,838,'No turn commanded' if k>=172 else 'Two teardrop tablets',19,muted,False)
views=[View(d)for d in json.load(gzip.open(D/'story_270101_1253.json.gz','rt'))]
assert all(v.meta['turn']==-1 for v in views)
def frame(k):
    im=Image.new('RGB',(W,H),'#fbfbf8');render.draw=d=ImageDraw.Draw(im)
    text(32,39,'FEEDER CUTAWAY    /    MATCHED START    /    TEARDROP    7 × 4.2 × 2.3 mm',20,green)
    text(32,99,'How can a tablet get out while the drum stays still?',45,navy)
    text(1886,91,f'{k/100:.2f} s',41,navy,True,'rm')
    for i,v in enumerate(views):v.draw(k,i)
    d.rectangle((0,927,W,H),fill=navy)
    notes=[(0,'Two tablets start above each feeder. Follow the pink tablet.'),
      (26,'The gold tablet turns sideways and drops between the moving teeth in the first two feeders.'),
      (76,'The pink tablet follows it underneath. At right, the fixed center strip keeps both tablets on the teeth.'),
      (139,'The pink tablet travels along the bed in the first two feeders. At right, the pair crowds the drum opening.'),
      (172,'One tablet escapes past the shaft at 1.718 s. The guard traps it. The center strip prevents the fall but leaves a jam.')]
    text(34,977,next(t for h,t in reversed(notes)if k>=h),26,'white')
    text(34,1034,'Selected simulation   /   Side projections with walls hidden   /   10 ms samples   /   62.5 µs solver step   /   Left and middle exceed overlap and pinch limits',20,'#c1d9dd',False)
    return im
if __name__=='__main__':
    if 'still'in sys.argv:
        for k in (83,172):frame(k).save(D/f'gap_{k}_270101_1255.png')
    else:
        enc=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'gap_270101_1255.mp4')],stdin=subprocess.PIPE)
        for k in range(10,226):enc.stdin.write(frame(k).tobytes()*{15:18,39:28,83:28,149:22,172:42,220:25}.get(k,1))
        enc.stdin.close()
        assert enc.wait()==0

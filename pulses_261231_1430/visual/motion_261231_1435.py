"""Kinematic comparison of two rail / V assemblies. Read mesh from Python and positions from the C++ driver."""
from pathlib import Path
from functools import lru_cache
from datetime import datetime
import io, math, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'source'
sys.dont_write_bytecode=True
sys.path.insert(0,str(SRC))
from walk_261231_1434 import PHASE, Pulse, staggered, shape, verify_mesh, engine, pitch

WIDTH,HEIGHT=1260,928
S=2
FPS=25
N=150
TRIGGER=.2825
BASE=PHASE[0]
ALT=staggered(Pulse(True,True),.5,1033)
verify_mesh(ALT)
DARK='#102F42'
MUTED='#4F6978'
DIM='#A8BDC6'
BG='#ECF2F4'
WHITE='#FFFFFF'
TURQ='#007786'
ORANGE='#C04919'
COLORS=[TURQ,ORANGE]
FILL=['#97DCD8','#FFBE8F']
SOFT=['#DDF4F1','#FFEBDD']
FONT=Path('/System/Library/Fonts/Supplemental')

# Use the original Rig::offsets with one commanded pulse. No particle simulation.
CPP=r"""
#define main original_main
#include "orbits_261231_1433.cpp"
#undef main
#include <iomanip>
int main(){
    Rig r;
    r.activeMask=30;r.p.stepsUs=125;r.it=1;
    double t;
    std::cin>>r.freq>>r.ry>>r.rz>>r.phase>>r.lift>>r.push>>r.control>>r.pulseCycles>>r.startBurst;
    std::cout<<std::setprecision(16);
    while(std::cin>>t) {
        r.offsets(t);
        for(int k=1;k<=4;++k) std::cout<<r.pos[k].y<<' '<<r.pos[k].z<<' ';
        std::cout<<'\n';
    }
}
"""
def sampled(exe,name):
    freq,ry,rz,phase,gain,limit,control,cycles=engine.motion(name)
    assert (freq,ry,rz,gain,limit,cycles)==(18,2.7,1.25,.8,-2,2)
    times=TRIGGER+(np.arange(N)/50-.5)/freq
    arg=' '.join(str(v) for v in [freq,ry,rz,phase,gain,limit,control,cycles,TRIGGER,*times])
    raw=subprocess.check_output([str(exe)],input=arg,text=True)
    motion=np.loadtxt(io.StringIO(raw)).reshape(N,4,2)
    phi=times*2*np.pi*freq
    env=gain*np.sin(np.pi*np.clip((times-TRIGGER)*freq/cycles,0,1))**2
    target=np.column_stack([ry*np.sin(phi),rz*np.cos(phi-np.deg2rad(control-1000))])
    assert np.allclose(motion[:,0],target,atol=1e-9)
    assert np.allclose(motion[:,1],target*phase,atol=1e-9)
    assert np.allclose(motion[:,2],target*env[:,None],atol=1e-9)
    assert np.allclose(motion[:,3],-motion[:,2],atol=1e-9)
    if name==ALT:
        crossings=[ry*np.sin(np.deg2rad(control-1000+x)) for x in (-90,90)]
        assert np.isclose(crossings[1]-crossings[0],4.5288210669)
        print('Upper stroke, Y endpoints (mm)',crossings,'center offsets',motion[N//2].tolist())
    return motion,env
@lru_cache(None)
def font(size,bold):
    fn=FONT/('Arial Bold.ttf' if bold else 'Arial.ttf')
    if not fn.exists():
        fn=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(fn),size*S)
def pt(a):return tuple(round(x*S) for x in a)
class Drawing:
    def __init__(self,img):
        self.im=img
        self.p=ImageDraw.Draw(img)
    def rect(self,x,y,w,h,c):
        self.p.rectangle(pt((x,y,x+w,y+h)),fill=c)
    def line(self,points,c,w=1):
        self.p.line([pt(v) for v in points],fill=c,width=max(1,round(w*S)),joint='curve')
    def dot(self,x,y,r,c):
        self.p.ellipse(pt((x-r,y-r,x+r,y+r)),fill=c)
    def poly(self,points,c):
        self.p.polygon([pt(v) for v in points],fill=c)
    def txt(self,x,y,t,size=17,bold=False,c=DARK,align='lm'):
        self.p.text(pt((x,y)),t,font=font(size,bold),fill=c,anchor=align)
    def dash(self,x,y,u,v,ink=DIM,d=6):
        a,b=np.array([x,y]),np.array([u,v]); n=max(round(np.linalg.norm(b-a)/(2*d)),1)
        for i in range(n):
            self.line([a+(b-a)*i/n,a+(b-a)*(i+.53)/n],ink,1.4)
    def dash_edge(self,a,c,color):
        count=max(round(np.linalg.norm(c-a)/14),1)
        for j in range(count):
            self.line([a+(c-a)*j/count,a+(c-a)*(j+.6)/count],color,3.5)
    def arrow(self,x,y,u,c):
        self.line([(x,y),(u,y)],c,2)
        self.poly([(u,y),(u-8,y+4),(u-8,y-4)],c)
class HalfView:
    def __init__(self,cx,name,exe):
        self.x,self.name=cx,name
        self.pos,self.env=sampled(exe,name)
        parts=shape(name,'H24')
        self.wings=[]
        for part in parts:
            if part['role']!='vee_wing':continue
            q=np.array(part['vertices'])[[0,1,5,4]][:,[0,2]]
            self.wings.append((part['move']-1,q))
        assert [m for m,q in self.wings]==([2,3] if name==ALT else [2,2])
        self.racks=[]
        for k in (1,2):
            path=[]
            for part in parts:
                if part['move']==k and part['role']=='capped_v':
                    v=np.array(part['vertices'])
                    path.extend(v[(np.abs(v[:,0])<1.41)&(v[:,2]>4.3),1:])
            self.racks.append(np.array(path))
        assert len(self.racks[0])==10 and len(self.racks[1])==(12 if name==ALT else 10)
        self.y0=self.racks[0][0,0]
        self.z0=self.racks[0][0,1]
        self.marker=[4,6 if name==ALT else 4]
        self.k=9.0
        self.origin=cx-self.k*45.425/2
    def background(self,b):
        x=self.x;a=self.name==ALT
        b.rect(x-299,101,598,737,WHITE)
        b.rect(x-299,101,598,4,TURQ if a else '#829BA7')
        b.txt(x,128,'Alternating   /   180°' if a else 'Synchronized   /   0°',25,True,DARK,'mm')
        b.txt(x,155,'Half-tooth offset   •   Retimed forward stroke' if a else 'Aligned teeth   •   Original inclined stroke',16,False,MUTED,'mm')
        b.rect(x-283,176,566,219,'#F5F8FA')
        b.txt(x-267,197,'V WINGS    /    END VIEW',15,True,MUTED)
        b.txt(x+267,197,'Two-cycle pulse',16,True,DARK,'rm')
        b.dash(x,216,x,373)
        b.dash(x-265,312,x+265,312)
        b.txt(x,269,'12 mm',17,True,DARK,'mm')
        b.line([(x-81.6,286),(x+81.6,286)],MUTED,1.5)
        for s in [-1,1]:
            b.line([(x+s*81.6,280),(x+s*81.6,292)],MUTED,1.5)
        b.txt(x-267,422,'STAIR HALVES    /    SIDE VIEW',15,True,MUTED)
        b.txt(x+207,422,'To drum',16,True,DARK,'rm');b.arrow(x+218,422,x+268,DARK)
        for j,y in enumerate([500,604]):
            b.rect(x-283,y-61,566,101,'#F5F8FA')
            b.txt(x-264,y-43,'LEFT' if j==0 else 'RIGHT',15,True,COLORS[j])
            b.dash(x-266,y,x+266,y)
            for m in range(6):
                u=self.origin+self.k*m*pitch
                b.dash(u,y-56,u,y+35,'#B8C9D1',4)
        b.txt(x-267,665,'SUPERIMPOSED EDGES',15,True,MUTED)
        b.txt(x+267,665,'4.54 mm offset at rest' if a else 'No offset at rest',16,True,DARK,'rm')
        for m in range(6):
            u=self.origin+self.k*m*pitch
            b.dash(u,688,u,806,'#B8C9D1',4)
        b.line([(x-260,799),(x+260,799)],DIM,1)
        b.txt(x,818,'Right teeth start half a pitch behind' if a else 'Orange dashes overlap the teal edge',15,False,MUTED,'mm')
    def frame(self,b,i):
        x=self.x
        pos=self.pos[i]
        for j,(m,wing) in enumerate(self.wings):
            dz=pos[m,1]
            v=np.array([x,312])+(wing-[0,48]+[0,dz])*[13.6,-13.6]
            b.poly(v,FILL[j]);b.line([*v,v[0]],COLORS[j],2.1)
            b.line(v[1:3],COLORS[j],4)
            u,y=v[1]
            b.dot(u,y,7,WHITE);b.dot(u,y,5,COLORS[j])
            b.line([(u,y),(u+(-1 if j else 1)*25,y)],COLORS[j],2.5)
            b.txt(x+(-159 if not j else 159),382,f'{dz:+.2f} mm' if abs(dz)>.005 else '0.00 mm',17,True,COLORS[j],'mm')
        b.txt(x,380,'From rest',15,False,MUTED,'mm')
        for j,y in enumerate([500,604]):
            dy,dz=pos[j]
            pts=np.array([self.origin,y])+(self.racks[j]-[self.y0,self.z0]+[dy,dz])*[self.k,-self.k]
            a,c=pts[0][0],pts[-1][0]
            b.poly([*pts,(c,y+36),(a,y+36)],FILL[j])
            b.line(pts,COLORS[j],3.5)
            u,v=pts[self.marker[j]]
            ref=y-self.k*(self.racks[j][self.marker[j],1]-self.z0)
            b.dash(u-44,ref,u+44,ref,DARK,4)
            b.dot(u,v,6,WHITE);b.dot(u,v,4,COLORS[j])
            b.txt(x-199,y-43,f'{dz:+.2f} mm',16,True,COLORS[j])
            path=pts+[0,764-y]
            if j==0:
                b.line(path,COLORS[j],5)
            else:
                for a,c in zip(path,path[1:]):
                    b.dash_edge(a,c,COLORS[j])

class Replay:
    def __init__(self,exe):
        self.views=[HalfView(322,BASE,exe),HalfView(938,ALT,exe)]
        self.back=Image.new('RGB',(WIDTH*S,HEIGHT*S),BG)
        b=Drawing(self.back)
        b.rect(0,0,WIDTH,87,DARK)
        b.txt(27,28,'Alternating the V wings and staircase',31,True,WHITE)
        b.txt(29,64,'KINEMATIC ILLUSTRATION    /    18 Hz    /    36× SLOW MOTION    /    NO CAPSULES',15,True,'#A4D8DB')
        b.dot(878,33,7,FILL[0]);b.txt(894,33,'Left half',18,True,WHITE)
        b.dot(1026,33,7,FILL[1]);b.txt(1042,33,'Right half',18,True,WHITE)
        b.dash(868,63,913,63,DIM)
        b.txt(930,63,'Rest position',16,False,WHITE)
        for view in self.views:view.background(b)
        b.txt(26,867,'V-wing pulse',20,True,DARK)
        b.txt(26,899,'Two orbits   •   111 ms   •   80% peak coupling',16,False,MUTED)
        x=499
        b.line([(x,892),(1221,892)],DIM,2)
        for u in range(25,125):
            y=892-33*self.views[0].env[u]/.8
            b.rect(x+u*4.8,y,5,892-y,'#AECFD1')
        b.txt(617,912,'Engage',14,False,MUTED,'mm')
        b.txt(1099,912,'Release',14,False,MUTED,'mm')
    def draw(self,i):
        im=self.back.copy();b=Drawing(im)
        for v in self.views:v.frame(b,i)
        u=499+i*4.8
        b.line([(u,850),(u,896)],DARK,2.5);b.dot(u,892-33*self.views[0].env[i]/.8,5,DARK)
        return im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)

def main():
    tag=datetime.now().strftime('%y%m%d_%H%M')
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        exe=Path(folder)/'sample'
        subprocess.run(['c++','-std=c++17','-O0','-I',str(SRC),'-x','c++','-','-o',str(exe)],input=CPP,text=True,check=True)
        film=Replay(exe)
        if '--check' in sys.argv:
            film.draw(75).save(HERE/f'preview_{tag}.png')
            return
        base=HERE/f'alternating_{tag}'
        film.draw(75).save(base.with_suffix('.png'))
        with subprocess.Popen(['ffmpeg','-loglevel','error','-n','-threads','1','-filter_threads','1','-f','rawvideo','-pix_fmt','rgb24','-s',f'{WIDTH}x{HEIGHT}','-r',str(FPS),'-i','-','-an','-vcodec','libx264','-crf','13','-pix_fmt','yuv420p','-threads','1','-movflags','+faststart',str(base.with_suffix('.mp4'))],stdin=subprocess.PIPE) as pipe:
            for i in range(N):
                image=film.draw(i)
                pipe.stdin.write(image.tobytes())
                image.save(Path(folder)/f'{i:03d}.png',compress_level=1)
            pipe.stdin.close()
            assert pipe.wait()==0
        subprocess.run(['ffmpeg','-loglevel','error','-n','-threads','1','-filter_complex_threads','1','-framerate',str(FPS),'-i',str(Path(folder)/'%03d.png'),'-filter_complex','split[a][b];[a]palettegen=stats_mode=full:max_colors=192[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0','-threads','1',str(base.with_suffix('.gif'))],check=True)
        print(base)
if __name__=='__main__':main()

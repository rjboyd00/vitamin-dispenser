"""Side projections of the single-capsule solver traces. All poses are sampled, never tweened."""
from pitchfilm_261231_1439 import *
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import math,sys
from datetime import datetime

W,H=1600,1024
INK='#103144'; TEXT='#36566A'; FAINT='#E8EFF3'; BG='#F1F5F7'; LINE='#CBDCE2'
TEAL='#007D80'; BLUE='#1A5AAB'; ORANGE='#D9591C'; LIGHT='#C8E9E6'; AMBER='#FFBE45'; GOLD='#864211'
D=ISOLATED[0]['diameter']; h=(ISOLATED[0]['length']-D)/2
S=2
@lru_cache(None)
def font(n,b):
    f=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if b else 'Arial.ttf')
    if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(f),round(n*S))
def P(x,y):return (round(x*S),round(y*S))
def label(x,y,t,n=22,c=INK,b=False,a='lm'):draw.text(P(x,y),t,font=font(n,b),fill=c,anchor=a)
def box(x,y,X,Y,c,r=0):draw.rounded_rectangle((*P(x,y),*P(X,Y)),radius=int(r*S),fill=c)
def line(pts,c,width=2):draw.line([P(*p) for p in pts],fill=c,width=round(width*S),joint='curve')
def dot(x,y,r,c):draw.ellipse((*P(x-r,y-r),*P(x+r,y+r)),fill=c)
def dash(a,b,col,w=2):
    x,y=a;u,v=b; n=max(1,math.ceil(math.hypot(u-x,v-y)/12))
    for i in range(n):
        line([(x+(u-x)*j/n,y+(v-y)*j/n) for j in (i,i+.61)],col,w)
def capsule(a,b,r,col):
    line([a,b],col,2*r);dot(*a,r,col);dot(*b,r,col)
class Panel:
    def __init__(self,k,num,arm,ar,title):
        self.arm,self.ar,self.title=arm,ar,title
        self.large=num==2
        self.cfg=c=cases[arm]
        self.x=28+(k%2)*784 if num==4 else 28
        self.y=126+(k//2 if num==4 else k)*412
        self.w=760 if num==4 else 1544
        self.scale=7.85 if num==4 else 9.05
        self.origin=self.x+(17 if num==4 else 322)
        self.edges=[]
        for m in (1,2):
            path=[]
            for o in shape(arm,'H24'):
                if o['move']!=m:continue
                v=np.array(o['vertices'])
                inn=v[np.isclose(abs(v[:,0]),1.4)]
                for y in sorted(set(inn[:,1])):
                    path.append((y,max(inn[inn[:,1]==y,2])))
            self.edges.append(path)
        a=ar[:,[16,19]]
        self.forces=np.r_[np.zeros((1,2)),a.cumsum(0)]
        self.score=next(r for r in records('isolated') if r['design']==arm and r['pill']=='BI1' and r['seed']=='0')
    def draw(self,i,last):
        x,y=self.x,self.y
        q=self.ar[i]; v=q[3]; z=q[4]; w=self.w; s=self.scale
        pos=lambda Y,Z:(self.origin+s*(Y+76),y+341-s*(Z-12))
        gain=v+56
        box(x,y,x+w,y+395,'white',14)
        if self.large:
            label(x+22,y+34,self.title,25,INK,True)
            label(x+22,y+73,f'{self.cfg.delay-1000}° orbit setting',22,TEXT)
            label(x+22,y+112,'9.085 mm pitch',21,TEXT)
            label(x+22,y+145,'4.54 mm offset',21,TEXT)
            label(x+22,y+223,'Center travel',21,TEXT)
            label(x+22,y+265,f'{gain:+.1f} mm',36,TEAL if gain>0 else INK,True)
            label(x+22,y+308,'from release',20,TEXT)
            box(x+280,y+19,x+282,y+374,FAINT)
        else:
            label(x+20,y+31,self.title,24,INK,True)
            label(x+w-18,y+31,f'{gain:+.1f} mm',24,TEAL if gain>0 else INK,True,'rm')
        # Inner edges only. The high outer rails, bottle, and side plates are omitted.
        for Y in (-56,-36,-16):
            dash(pos(Y,44),pos(Y,12),LINE,1.4)
        xa,ya=pos(-12.675,24);xb,yb=pos(12.675,12.95)
        box(xa,ya,xb,yb,'#EAF0F4',5)
        line([pos(-12.675,24),pos(-12.675,12.95),pos(12.675,12.95),pos(12.675,24)],'#87A5B6',3)
        line([pos(-21.675,27.2),pos(-12.675,24)],'#5F7687',6)
        for m in [1,0]:
            path=[pos(Y+q[8+2*m],Z+q[9+2*m]) for Y,Z in self.edges[m]]
            line(path,ORANGE if m else TEAL,3.8)
            for a,b in zip(path[::2],path[1::2]):
                line([a,(a[0],a[1]+11)],ORANGE if m else TEAL,2)
        for u in range(max(0,i-240),i,12):
            dot(*pos(self.ar[u,3],self.ar[u,4]),2.6,'#BC8130')
        start=pos(v-h*q[6],z-h*q[7]);end=pos(v+h*q[6],z+h*q[7])
        capsule(start,end,s*D*.5,GOLD)
        capsule(start,end,s*D*.5-2.4,AMBER)
        line([start,end],'#FFE2A3',2.3)
        dot(*pos(v,z),4.6,GOLD)
        if self.large:label(*pos(-56,9.5),'Release',18,TEXT,False,'mm')
        label(*pos(0,9.5),'Pocket',18,TEXT,False,'mm')
        # Upward components of the tooth normal impulses over the previous 12 ms.
        imp=self.forces[i+1]-self.forces[max(0,i+1-24)]
        total=imp.sum()
        if not self.large:
            label(x+355,y+364,'Travel from release',18,TEXT,False,'mm')
        if self.large:
            x1=x+1210
            label(x1,y+57,'Tooth support',22,INK,True)
            label(x1,y+90,'Previous 12 ms',19,TEXT)
            for j,(name,c) in enumerate([('Left',TEAL),('Right',ORANGE)]):
                yy=y+141+j*59
                label(x1,yy,name,21,c,True)
                box(x1+70,yy-7,x1+238,yy+7,FAINT,5)
                if total>.001 and imp[j]>0:box(x1+70,yy-7,x1+70+168*imp[j]/total,yy+7,c,5)
                label(x1+300,yy,f'{imp[j]/total:.0%}' if total>.001 else '–',20,TEXT,True,'rm')
            state='No tooth load' if total<=.001 else 'Shared load' if min(imp)>.40*total else ('Left loaded' if imp[0]>imp[1] else 'Right loaded')
            label(x1,y+260,state,24,INK,True)
            if last:label(x1,y+324,'Seated' if self.score['seat']=='0' else 'Unseated',25,TEAL if self.score['seat']=='0' else GOLD,True)
        else:
            z0=x+14
            label(z0,y+363,'Contact',17,TEXT)
            for j,(key,c) in enumerate([('L',TEAL),('R',ORANGE)]):
                xx=z0+83+j*42
                box(xx,y+348,xx+34,y+378,c if imp[j]>.001 else FAINT,5)
                label(xx+17,y+364,key,18,'white' if imp[j]>.001 else TEXT,True,'mm')
class Film:
    def __init__(self,kind):
        a=np.load(next(HERE.glob('poses_2*.npz')))
        b=np.load(next(HERE.glob('pitch8_2*.npz')))
        self.kind=kind
        labels={'handoff':'What makes a capsule walk uphill?', 'pitch':'What changes when teeth get closer?', 'offset':'How far should the two rows be staggered?'}
        self.title=labels[kind]
        self.stride=4 if kind=='handoff' else 8
        self.speed=80//self.stride
        self.subtitle={'handoff':'Same half-tooth stagger and 180° alternation. Only the orbit timing changes.',
           'pitch':'All rows alternate at 18 Hz and use the 115° orbit. The right row starts a quarter pitch behind.',
           'offset':'Eight teeth at 5.68 mm pitch. Both rows alternate at 18 Hz with the 115° orbit.'}[kind]
        if kind=='handoff':arms=[(FILM[k],a[f'{k}_BI1_0'],t) for k,t in [(0,'Forward on top'),(1,'Original timing')]]
        elif kind=='offset':arms=[(arm,b[f'x{k*25}'],f'{k*25}% offset    /    {k*RUN/32:.2f} mm') for k,arm in enumerate(N8)]
        else:
            arms=[(FILM[3],a['3_BI1_0']),(FILM[4],a['4_BI1_0']),(N8[1],b['x25'])]
            extra=np.load(next(HERE.glob('pitch5_2*.npz')))
            arms.insert(1,(saw(5,.25,beta=115),extra['x25']))
            arms=[(arm,q,f'{cases[arm].teeth} teeth    /    {RUN/cases[arm].teeth+1e-8:.2f} mm pitch') for arm,q in arms]
        self.panels=[Panel(i,len(arms),*c) for i,c in enumerate(arms)]
        self.n=min(len(p.ar) for p in self.panels)-1
    def render(self,i):
        global draw
        im=Image.new('RGB',(S*W,S*H),BG);draw=ImageDraw.Draw(im)
        box(0,0,W,110,INK)
        label(28,37,self.title,35,'white',True)
        label(30,81,self.subtitle,21,'#C5E7ED')
        label(1566,36,f'{i*.5:,.1f} ms',29,'white',True,'rm')
        label(1566,79,f'{self.speed}× slower    /    single capsule',21,'#C5E7ED',False,'rm')
        for p in self.panels:p.draw(i,i==self.n)
        box(0,950,W,1024,'white')
        for k,(name,c) in enumerate([('Left saw',TEAL),('Right saw',ORANGE),('Capsule',AMBER)]):
            x=35+158*k;dot(x+5,985,8,c);label(x+24,985,name,21,INK,True)
        if len(self.panels)==4:msg='L / R marks tooth contact in the last 12 ms. Travel is measured from release.'
        else:msg='Bars show each row’s share of upward normal impulse. Side view shows inner edges.'
        label(1566,986,msg,21,TEXT,False,'rm')
        box(0,944,W*i/self.n,949,TEAL)
        return im.resize((W,H),Image.Resampling.BILINEAR)
    def save(self,preview=False):
        name=HERE/f'{self.kind}_{stamp()}'
        self.render(477).save(name.with_suffix('.png'))
        if preview:return
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25','-i','-','-an','-vcodec','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','17','-threads','2','-movflags','+faststart',str(name.with_suffix('.mp4'))]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
            for i in [0]*12+list(range(0,self.n,self.stride))+[self.n]*35:
                if i not in (0,self.n) or i!=locals().get('prev'):frame=self.render(i).tobytes()
                enc.stdin.write(frame);prev=i
            enc.stdin.close()
            assert enc.wait()==0
        print(name,flush=True)
if __name__=='__main__':
    for k in ['handoff','pitch','offset']:Film(k).save('--preview' in sys.argv)

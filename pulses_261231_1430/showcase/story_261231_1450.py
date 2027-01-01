"""A captioned short film. Contact replays and drum geometry are from the saved trials."""
from shots_261231_1449 import *
import math,cv2
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from scipy.spatial import ConvexHull
cv2.setNumThreads(1)
BG='#061523'; TEAL='#59E5D2'; PAPER='#F5FAFA'; SOFT='#BFD1D9'; SUB='#93B7C5'; DARK='#0D2A3B'
BLUE='#538EDF'; ORANGE='#FF9863'; YELLOW='#FFBF4E'
W,H=1280,720
@lru_cache(None)
def font(size,weight):
    return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',size,index=weight)
def tag(x,y,t,size=26,c=SOFT,weight=5,align='lm'):
    b=d.textbbox((x,y),t,font=font(size,weight),anchor=align)
    assert b[0]>=0 and b[2]<W and b[1]>=0 and b[3]<H,(t,b)
    d.text((x,y),t,font=font(size,weight),fill=c,anchor=align)
def words(y,arr,size=32,c=SOFT,x=64,b=5,space=45):
    for i,t in enumerate(arr):tag(x,y+i*space,t,size,c,b)
def line(xys,col,width=2):d.line(xys,fill=col,width=width,joint='curve')
def disc(pt,r,c):
    x,y=pt;d.ellipse((x-r,y-r,x+r,y+r),c)
def rod(a,b,r,c):
    line([a,b],c,round(r*2));disc(a,r,c);disc(b,r,c)
def pill(pt,axis,scale,size=(23.06,8.34),col=YELLOW):
    l,diam=size
    u,v=axis
    a,b=[(pt[0]+m*u*scale*(l-diam)/2,pt[1]+m*v*scale*(l-diam)/2) for m in [-1,1]]
    r=scale*diam/2
    rod(a,b,r+2.2,BG)
    rod(a,b,r,col)
    if col==YELLOW:
        rod((a[0],a[1]-r*.36),(b[0],b[1]-r*.36),r*.25,'#FFDA8C')
        if math.hypot(u,v)>.5:
            scale=r/math.hypot(u,v)
            line([(pt[0]-v*scale*m,pt[1]+u*scale*m) for m in (-.96,.96)],'#CC7B2D',2)
def title(no,theme):
    tag(65,56,f'0{no}   /   {theme.upper()}',21,TEAL,0)
    tag(1214,56,'SIMULATION',18,SUB,2,'rm')
def legend(x,y,col,txt):
    disc((x,y),7,col);tag(x+20,y,txt,22,SOFT,2)
def load(name):return np.load(next((ROOT/'loaded_video').glob(name+'*.npz')))
test=load('pitch_layout')['walk']
old=load('layout_BI1')['prior']
flip=np.load(next(HERE.glob('flip_*npz')))
solo=np.load(next((ROOT/'video').glob('poses_2*.npz')))['1_BI1_0']
motion=next((HERE/'hero').glob('orbit_2*mp4'))
landing=Image.open(sorted((HERE/'hero').glob('hero_still159*png'))[-1]).convert('RGB')
assert landing.size==(W,H)
def opening(i,count):
    tag(64,92,'A VITAMIN DISPENSER',23,TEAL,0)
    words(209,['One capsule','at a time.'],75,PAPER,64,0,86)
    words(439,['I want to screw in a bottle,','set a daily count, and let','the dispenser do the rest.'],32,SOFT,64,5,44)
    tag(65,646,'OPEN-SOURCE DESIGN   /   SIMULATION',18,SUB,2)
@lru_cache(None)
def contour(arm,side):
    pts=[]
    for o in shape(arm,'H24'):
        if o['move']!=side:continue
        v=np.array(o['vertices'])
        inner=v[np.isclose(abs(v[:,0]),1.4)]
        for y in sorted(set(inner[:,1])):
            pts.append((y,max(inner[inner[:,1]==y,2])))
    return pts
def stairs(arm,q,x,y,s,diam=(23.06,8.34)):
    def coord(u,z):return (x+(u+75)*s,y-z*s)
    for m,col in [(2,ORANGE),(1,TEAL)]:
        pts=[coord(u+q[6+m*2],z+q[7+m*2]) for u,z in contour(arm,m)]
        for a,b in zip(pts,pts[1:]):
            if b[0]-a[0]>.1:line([a,(a[0],a[1]+.8*s)],col,2)
        line(pts,col,max(3,round(s*.46)))
    line([coord(-21.675,27.2),coord(-12.675,24)],SUB,6)
    line([coord(-12.675,24),coord(-12.675,12.95),coord(12.675,12.95),coord(12.675,24)],'#527587',4)
    pill(coord(q[3],q[4]),(q[6],-q[7]),s,diam)
def walking(i,count):
    title(1,'The stairs')
    tag(63,126,'How do you walk a capsule uphill?',51,PAPER,0)
    tag(65,194,'I split the track in two. As one row rises, the other drops.',31,SOFT,5)
    k=min(1080,max(0,i-9)*5)
    stairs(START,solo[k],143,726,10.65)
    legend(86,611,TEAL,'Left row');legend(300,611,ORANGE,'Right row')
    tag(942,623,'Drum pocket',23,PAPER,2,'mm')
    tag(64,672,'SIDE VIEW    /    SLOW MOTION',17,SUB,2)
rotor=[]
for o in shape(START,'H24'):
    if not o['rotor'] or o['id'] in (125,129):continue
    v=np.array(o['vertices'])[:,[0,2]]
    rotor.append(v[ConvexHull(v).vertices])
def drum(i,count):
    title(2,'The dispenser')
    words(167,['One pocket,','one capsule.'],63,PAPER,64,0,74)
    words(371,['A capsule fits in a groove','along the drum. As the drum','turns, the capsule drops out.'],30,SOFT,64,5,43)
    tag(64,637,'END VIEW    /    SLOW MOTION',17,SUB,2)
    q=test[min(440,240+i)]
    u=q[1];c,s=math.cos(u),math.sin(u)
    r=np.array([[c,-s],[s,c]])
    cx=904;cy=356;scale=9
    for j in range(40):
        if abs(math.cos(j*math.pi/20))<.32:continue
        arc=j*9;d.arc((cx-209,cy-209,cx+209,cy+209),arc,arc+9,fill='#436379',width=8)
    for v in rotor:
        p=v@r
        pts=[(cx+scale*x,cy-scale*z) for x,z in p]
        d.polygon(pts,fill='#117D90',outline='#117D90',width=2)
    disc((cx,cy),56,DARK);disc((cx,cy),24,'#204C5C')
    for j in range(6):
        a=j*math.pi/3+u
        disc((cx+94*math.cos(a),cy+94*math.sin(a)),7,'#54B7BA')
    if q[4]>-31.99:pill((cx+q[2]*scale,cy-q[4]*scale),(q[5],-q[7]),scale)
    else:tag(cx,622,'1 capsule released',28,YELLOW,0,'mm')
def jam(i,count):
    title(3,'The problem')
    words(168,['One sideways','capsule can','stop the line.'],57,PAPER,64,0,67)
    words(435,['The gold capsule bridges','the opening. Even when the','two shelves pulse together,','nothing reaches the stairs.'],29,SOFT,64,5,40)
    tag(64,642,'END VIEW    /    AN EARLY TEST',17,SUB,2)
    # The dominant direct span in the fourth loading window, from the old synchronized rig.
    a=old[1638+int(round((i/(count-1))*111))]
    q=a[2:-8].reshape(16,6);s=13.1
    point=lambda x,z:(923+x*s,579-(z-44)*s)
    for sign in (-1,1):
        d.polygon([point(sign*x,z+a[-3]) for x,z in [(6,45),(6,48),(15.45,54.3315),(15.45,45)]],TEAL)
        line([point(sign*16,44),point(sign*16,81)],'#456E82',6)
    for j in sorted(range(16),key=lambda x:(x==5,q[x,1])):
        x,y,z,ux,uy,uz=q[j]
        if z<40 or z>75:continue
        pill(point(x,z),(ux,-uz),s,col=YELLOW if j==5 else '#588699')
    for x in (-6,6):line([point(x,43),point(x,41)],TEAL,3)
    line([point(-6,42),point(6,42)],TEAL,2)
    tag(923,645,'12 mm opening',23,TEAL,2,'mm')
def reverse(i,count):
    title(4,'The experiment')
    tag(64,127,'What if I flip the teeth?',51,PAPER,0)
    tag(64,191,'Same start. Same motion. Flipping the teeth also raises the last edge.',29,SOFT,5)
    k=min(266,max(i-9,0))
    for j,name in enumerate(['saw','reverse']):
        x=42+j*614
        tag(x+293,272,['Original teeth','Reversed teeth'][j],27,TEAL,0,'mm')
        q=flip[name][k]
        stairs(Saw(2,name,6.).tag,q,x+10,587,6.25,(23.4,8.56))
        if i>266:tag(x+293,574,['Still on the stairs','In the pocket'][j],24,YELLOW,2,'mm')
    tag(64,651,'ONE SIMULATED EXAMPLE    /    22.71 mm TOOTH SPACING',17,SUB,2)
def grid(i,count):
    title(5,'The scorecard')
    tag(64,132,'Eight chances to get it right.',49,PAPER,0)
    tag(64,198,'I tried the original design with 48 different starting piles.',29,SOFT,5)
    colors=[TEAL,YELLOW,ORANGE]
    for j in range(48):
        x=83+(j%8)*59;y=286+(j//8)*56
        g=0 if j<20 else 1 if j<30 else 2
        col=colors[g] if j<max(0,(i-3)*.57) else '#244255'
        d.rounded_rectangle((x,y,x+38,y+38),radius=10,fill=col)
    for j,(n,t,tt) in enumerate([('20','Eight single drops','No warning in the model'),('10','Eight single drops','Possible squeezing detected'),('18','Missed a drop or stalled','Some runs stopped early')]):
        y=312+j*113
        tag(638,y,n,56,colors[j],0);tag(743,y-14,t,28,PAPER,2);tag(743,y+25,tt,24,SOFT,5)
    tag(65,651,'EACH SQUARE IS ONE EIGHT-COMMAND TEST',17,SUB,2)
def close(i,count):
    tag(64,94,'THE NEXT STEP',22,TEAL,0)
    words(207,['Can it work','in real life?'],66,PAPER,64,0,81)
    words(407,['I’m testing new shapes on screen.','Then I can 3D print the best ones','and film them with dummy capsules.'],28,SOFT,64,5,42)
    tag(65,644,'CONCEPT ONLY   /   NO PHYSICAL TESTS YET',17,SUB,2)
scenes=[(opening,160),(walking,224),(drum,213),(jam,192),(reverse,306),(grid,228),(close,160)]
def render(show,i,count,bg=None):
    global d
    frame=bg.copy() if bg is not None else Image.new('RGB',(W,H),BG)
    d=ImageDraw.Draw(frame)
    show(i,count)
    if show not in (opening,close):
        line([(64,698),(1215,698)],'#214151',3)
        line([(64,698),(64+1151*i/(count-1),698)],TEAL,3)
    return frame
def main(preview):
    cap=cv2.VideoCapture(str(motion))
    if not preview:
        dest=HERE/f'one_capsule_{stamp()}.mp4'
        cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25','-i','-','-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-preset','fast','-threads','2','-movflags','+faststart',str(dest)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    else:
        proof=Image.new('RGB',(1280,1440),BG)
    for j,(fn,n) in enumerate(scenes):
        for i in ([n-18] if preview else range(n)):
            bg=None
            if fn==opening:
                if preview:cap.set(cv2.CAP_PROP_POS_FRAMES,i)
                ok,c=cap.read();assert ok
                bg=Image.fromarray(c[:,:,::-1])
            if fn==close:bg=landing
            frame=render(fn,i,n,bg)
            if preview:proof.paste(frame.resize((640,360)),((j%2)*640,(j//2)*360))
            else:
                if fn==opening and i==100:frame.save(dest.with_suffix('.png'))
                phase=min(i,n-1-i)/6
                if phase<1:frame=Image.blend(Image.new('RGB',(W,H),BG),frame,.25+.75*phase)
                proc.stdin.write(frame.tobytes())
    cap.release()
    if preview:proof.save(HERE/f'proof_{stamp()}.png')
    else:
        proc.stdin.close();assert proc.wait()==0;print(dest,sum(n for _,n in scenes))
if __name__=='__main__':main('--preview' in sys.argv)

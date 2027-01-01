"""Case 9404 side and end views. Identical initial state with two recorded schedules."""
from view_270101_1535 import *
def txt(x,y,s,size=22,c=navy,b=True,anchor='lm'):
    f=font(size,b)
    bx=d.textbbox((x,y),s,font=f,anchor=anchor)
    assert bx[0]>=0 and bx[2]<=W,(s,bx)
    d.text((x,y),s,font=f,fill=c,anchor=anchor)
def badge(x,y,s,c):
    l=font(19,True).getlength(s)
    d.rounded_rectangle((x,y,x+l+28,y+39),8,c)
    txt(x+14,y+20,s,19,'white')
def dot(x,y,color,r=8):
    d.ellipse((x-r,y-r,x+r,y+r),fill=color,outline='white',width=2)
def status(t,j):
    if t<873:return 'Approaching the drum'
    if t<900:return 'Center ray interrupted'
    if t<940:return ['Jaws begin to close','Jaws remain open'][j]
    if t<945:return ['Gap is narrowing','Jaws begin to close'][j]
    if t<980:return ['Caplet rolls toward its edge','More room as the drum opens'][j]
    if t<1100:return ['Caplet caught on edge','Caplet enters the pocket'][j]
    if t==1100:return 'First check denied'
    if t<1140:return 'Jaws reopen'
    if t<1210:return ['Caplet drops onto its edge','Caplet rolls toward its face'][j]
    if t<1480:return ['Upright on the floor','Nearly flat on the floor'][j]
    if t<1620:return ['Second check denied','First clear check'][j]
    if t==1620:return ['Retry in progress','Recheck passes'][j]
    if not j:return 'Turn withheld' if t>=1860 else 'Last closure'
    return 'One exit at 2,357.75 ms'if t>=2358 else 'Drum turning'
def note(t):
    notes=[(0,'A single caplet approaches the rotating pocket. Both runs use the same starting position and sensor errors.'),
           (873,'Three samples of a blocked beam, taken 10 ms apart, register the arrival at 900 ms.'),
           (900,'Left closes immediately. Right waits 40 ms. The drum is still swinging into loading position.'),
           (930,'Both caplets approach 4° of tilt, then begin rolling before either jaw makes contact.'),
           (945,'First jaw contact occurs at 945 ms in A and 970.25 ms in B. Watch how the two caplets roll.'),
           (976,'The early closure catches the caplet on edge. With the later closure, the caplet has more room to settle.'),
           (1100,'Both checks fail. The center line is blocked in both runs. The left jaws also fall short of closing.'),
           (1120,'The jaws reopen. The caplet on the left falls straight down, still on edge.'),
           (1150,'The right caplet rolls flat after the center ray clears. The left stays upright through two retries.'),
           (1480,'Both jaw gaps measure 3.30 mm. Only the upright caplet blocks the center ray.'),
           (1620,'After a 140 ms wait, the right drum can turn. The left jaws are making one last attempt.'),
           (1860,'The left run remains paused at its last check. The right drum completes its turn.'),
           (2358,'Smaller solver steps changed the arrival time. Neither schedule released a caplet in those reruns.')]
    return next(s for n,s in reversed(notes) if t>=n)
def frame(t):
    global d
    im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
    txt(42,36,'NARROW INSERT    /    SINGLE CAPLET    /    MODEL 9404    /    10.3 × 5.2 × 3.6 mm',19,green)
    txt(40,93,'Why a single caplet blocks the turn',44)
    for u,c,s in [(1110,purple,'Jaws'),(1260,green,'Clear ray'),(1452,red,'Blocked ray')]:
        dot(u,91,c,11);txt(u+21,92,s,21)
    for j,r in enumerate(runs):
        x=42+j*838;y=184
        z=t if j else min(1860,t)
        txt(x,151,['A    Immediate close    /    75 ms','B    40 ms delay    /    120 ms close'][j],25)
        txt(x+w,151,('Paused   ' if not j and t>1860 else '')+f'{z:,} ms',22,mu,True,'rm')
        side=t<900;rotate=j and t>1620
        mode=1 if side else 3 if rotate and t<2310 else 4 if rotate else 2
        pic,project=r.render(z,mode,(z-1620)/690)
        im.paste(pic,(x,y))
        rays=r.rays[z]
        gap=10.1-r.q[z,5]-r.q[z,6]
        if not rotate:
            if not side:
                for L,v in zip(r.origin,rays):
                    u,b=project(L)
                    dot(u+x,b+y,red if v>=0 else green,8)
                if z>=1220:
                    points=[(x+u,y+v)for u,v in [project([xx,0,math.sqrt(484-xx*xx)])for xx in np.linspace(-7.7,7.7,251)]]
                    for k in range(0,245,11):d.line(points[k:k+6],fill=navy,width=2)
            badge(x+18,y+15,'Center blocked'if rays[1]>=0 else 'Center clear',red if rays[1]>=0 else green)
            txt(x+w-21,y+37,f'Gap   {gap:.2f} mm',21,navy,True,'rm')
            if z>=1480 and not j:
                u,v=project(r.origin[1]);u+=x;v+=y
                d.line([(u+10,v),(u+75,v-113),(x+w-53,v-113)],red,3)
                txt(x+w-53,v-135,'Top   22.90 mm',20,red,True,'rm')
                txt(x+w-53,v-90,'Ray   22.71 mm',20,navy,True,'rm')
            if z>=1860:badge(x+20,y+h-56,'0 exits',navy)
        else:
            badge(x+18,y+16,f'Drum   {math.degrees(r.q[z,4]):.1f}°',navy)
            if z>=2310:
                _,v=project([0,0,-32]);v+=y
                for u in range(x+17,x+w-30,18):d.line((u,v,u+10,v),fill=navy,width=2)
                txt(x+25,v-21,'Exit plane',20)
                if z>=2358:badge(x+w-112,y+16,'1 exit',green)
        col=red if (t==1100 or not j and t>=1480)else green
        txt(x,691,status(z,j),25,col)
        txt(x+w,691,('Pre-turn tilt' if rotate else 'Face tilt')+f'   {r.tilt[min(z,1620)]:.1f}°',21,mu,True,'rm')
        # Each point is measured. The shaded span marks the first target closure.
        horizon=1620
        px=lambda tt: x+55+(w-64)*(tt-860)/(horizon-860)
        py=lambda tilt: 794-tilt*.82
        le,ri=[(900,975),(940,1060)][j]
        d.rectangle((px(le),718,px(ri),795),fill='#e9e1f5')
        for theta in (0,90):
            d.line((px(860),py(theta),px(horizon),py(theta)),fill='#b7cbd4',width=1)
            txt(x+36,py(theta),str(theta)+'°',16,mu,False,'rm')
        for tt in [1100,1480,1620]:
            d.line((px(tt),719,px(tt),795),fill='#bac8cd',width=2)
        hi=min(horizon,z)
        path=[(px(u),py(r.tilt[u]))for u in range(860,hi+1)]
        if len(path)>1:d.line(path,fill=navy,width=3,joint='curve')
        if path:dot(*path[-1],navy,7)
    d.rectangle((0,818,W,H),fill=navy)
    txt(42,856,note(t),24,'white')
    mode='Side cutaway' if t<900 else 'End cutaway'
    txt(42,900,mode+'    /    Face tilt from 860 to 1,620 ms    /    Purple shading marks each initial closure command    /    90° is on edge',20,'#d3e5eb',False)
    txt(42,942,'MuJoCo    /    62.5 µs step    /    Housing and drum ends hidden    /    Ray centers enlarged    /    Variable playback speed    /    Simulation only',18,'#b7d4da',False)
    return im
if __name__=='__main__':
    if 'test'in sys.argv:
        g=Image.new('RGB',(W,2*H))
        for n,t in enumerate([880,930,980,1100,1180,1480,1860,2358]):
            g.paste(frame(t).resize((864,486)),(n%2*864,n//2*486))
        g.save(D/'test_270101_1535.png')
    else:
        frame(1480).save(D/'edge_270101_1537.png')
        fp=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','1','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'edge_270101_1537.mp4')],stdin=subprocess.PIPE)
        count=0
        for group in [range(854,900),range(900,1000),range(1000,1100,5),range(1100,1220,2),range(1220,1620,10),range(1620,2310,10),range(2310,2374,2)]:
            for t in group:
                n={854:26,880:14,900:22,930:17,945:20,980:17,1100:37,1140:11,1220:22,1480:47,1620:35,1860:12,2358:60}.get(t,1)
                data=frame(t).tobytes()
                for _ in range(n):fp.stdin.write(data)
                count+=n
            print(count,flush=True)
        fp.stdin.close()
        assert fp.wait()==0

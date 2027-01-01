"""Render both starts, align by event for playback, and plot measured curtain intervals."""
from project_270101_1505 import *

def txt(x,y,t,px,c=navy,b=True,anchor='lm'):
    f=font(px,b)
    box=draw.textbbox((x,y),t,anchor=anchor,font=f)
    assert box[0]>=0 and box[2]<W,(t,box)
    draw.text((x,y),t,font=f,fill=c,anchor=anchor)
def box(x,y,a,b,c):
    draw.rounded_rectangle((x,y,x+a,y+b),radius=9,fill=c)
def badge(x,y,s,c):
    wid=math.ceil(font(19,True).getlength(s))+28
    box(x,y,wid,37,c)
    txt(x+14,y+19,s,19,'white')
def dotted(x0,x1,y,c):
    for x in range(int(x0),int(x1)-10,18):draw.line((x,y,x+10,y),c,3)
def face(x,top,r,pro):
    # Render real ray centers and the virtual radius of the bare drum.
    def xyz(a,z):
        u,v=pro([a,0,z])
        return x+u,top+v
    v=[]
    for a in np.linspace(-8.,8.,241):
        v.append(xyz(a,np.sqrt(22**2-a*a)))
    for j in range(0,len(v)-6,10):
        draw.line(v[j:j+6],fill='#133046',width=2)
    for j in (-1,0,1):
        xc,yc=xyz(float(r.meta['dx'])+3.5*j,float(r.meta['dz'])+(22.35 if j else 22.65))
        draw.ellipse((xc-6,yc-6,xc+6,yc+6),fill='white',outline=navy,width=2)
        draw.ellipse((xc-2,yc-2,xc+2,yc+2),fill='#0a6769')
    xa,ya=xyz(-3.5+float(r.meta['dx']),22.35+float(r.meta['dz']))
    draw.line((xa-7,ya,xa-21,ya,x+178,top+95,x+85,top+95),navy,2)
    txt(x+85,top+76,'Clear rays',20)
    xb,yb=xyz(7.8,np.sqrt(22**2-7.8**2))
    draw.line((xb,yb,xb+65,top+98,x+w-66,top+98),navy,2)
    txt(x+w-66,top+78,'22 mm radius',19,navy,True,'rm')
def event_time(k,m,j):
    if m==0:return runs[j].turn
    if m==1:return np.interp(k,[0,47,70,96],[[651,790,843.25,940],[315,399.25,445,590]][j])
    if m==2:return np.interp(k,[0,25,49,81,94,110,137,151],[[940,994,1060,1080,1100,1120,1200,1240],[590,950,1100,1480,1528.5,1590,1860,2000]][j])
    if m==3:return np.interp(k,[0,100,112],[runs[j].turn,runs[j].turn+650,[1971.5,2713][j]])
    return [1971.5,2713][j]+k*.5

def stripe(x,r,t,j,complete):
    # Shared scale. Each chart begins exactly 8 ms before the first material occludes its plane.
    u=min(a[0] for a in r.intervals)-8
    if complete:t=u+52
    X=lambda z:x+123+((z-u)/52)*(w-137)
    for idx,(label,channels,color) in enumerate([('First',[r.intervals[0]],colA),('Second',[r.intervals[1]],colB),('Curtain',r.pulses,navy)]):
        y=681+idx*31
        txt(x+8,y,label,18,mu if idx<2 else navy)
        draw.rounded_rectangle((X(u),y-9,X(u+52),y+9),radius=5,fill='#dce6eb')
        for a,b in channels:
            if t>=a:draw.rectangle((X(a),y-9,X(min(t,b)),y+9),fill=color)
    if not complete:
        draw.line((X(t),667,X(t),759),red,2)
    detail='0.50 ms overlap'if not j else '14.50 ms clear'
    lo,hi=sorted((r.intervals[0][0],r.intervals[1][1])) if not j else sorted((r.intervals[1][0],r.intervals[0][1]))
    if t>=hi:
        center=X((hi+lo)/2)
        draw.line((X(lo),757,X(lo),767,X(hi),767,X(hi),757),red,2)
        txt(center,785,detail,18,red,True,'mm')
    txt(x+w-14,785,'52 ms',16,mu,False,'rm')
def frame(mode,k):
    global draw
    im=Image.new('RGB',(W,H),paper)
    draw=ImageDraw.Draw(im)
    tag=['DOUBLE EXIT   /   TWO REPLAYS','01   /   ARRIVAL','02   /   JAW CHECK','03   /   ROTATION','04   /   OUTLET','05   /   RESULTS'][mode]
    title=['Two ways to load a double','A second caplet reaches the pocket','The jaws close above both pairs','Two pieces travel with each drum','What the exit detector would see','One pocket. Two different signals.'][mode]
    txt(42,38,'DISPENSER STUDY    /    '+tag,19,green)
    txt(40,91,title,43)
    for i,(label,cl) in enumerate([('First in',colA),('Second in',colB),('Jaws',purple)]):
        u=1182+179*i
        draw.ellipse((u,79,u+21,100),fill=cl)
        txt(u+33,91,label,21)
    for j,r in enumerate(runs):
        x=42+j*838
        y=183
        t=round(event_time(k,mode if mode!=5 else 0,j)*4)/4
        label=['A   Stacked    /    8178','B   Side by side    /    1984'][j]
        txt(x,150,label,27)
        txt(x+w,150,['13.0 × 6.0 × 3.1 mm','10.3 × 6.0 × 3.2 mm'][j],21,mu,False,'rm')
        pic,pro=r.render(t,mode,k/112)
        im.paste(pic,(x,y))
        z=int(t*4)
        gap=10.1-r.q[z,5:7].sum()
        angle=math.degrees(r.q[z,4])
        if mode in (0,5)or mode==2 and k==151:
            face(x,y,r,pro)
        if mode==4:
            plane=y+pro([0,0,-32])[1]
            shade=red if any(a<=t<b for a,b in r.intervals)else navy
            dotted(x+18,x+w-16,plane,shade)
            txt(x+28,plane-24,'Exit plane',19,shade)
            for body in r.ids:
                u,v=pro(r.pose[z,body+7,:3]);u+=x;v+=y
                if y+8<v<y+h-8:
                    draw.ellipse((u-5,v-5,u+5,v+5),fill='white',outline=navy,width=2)
            count=sum(t>=v for v in r.center)
            runs_seen=sum(t>=v[0]for v in r.pulses)
            badge(x+19,y+18,f'{count} exit'+(''if count==1 else 's'),navy)
            badge(x+w-166,y+18,f'{runs_seen} pulse'+(''if runs_seen==1 else 's'),red if runs_seen==1 else green)
            txt(x+w-24,y+h-30,f'{t:.2f} ms',21,navy,True,'rm')
        elif mode==5:
            badge(x+20,y+18,'2 exits',navy)
            badge(x+w-166,y+18,'2 pulses'if j else '1 pulse',green if j else red)
        else:
            if mode==1:
                gate=pro([0,-12.375,20.])[0]+x
                draw.line((gate,y+h-76,gate,y+h-42),navy,3)
                badge(gate-70,y+h-50,'Pocket inlet',navy)
            if mode!=1:badge(x+18,y+17,f'Gap   {gap:.2f} mm' if mode!=3 else f'Drum   {abs(angle):.1f}°',navy)
            if mode==2:
                blocked=r.signals[int(t//10),2]
                badge(x+w-195,y+17,'Blocked'if blocked else 'Rays clear',red if blocked else green)
            if mode==3:
                txt(x+w-22,y+40,f'+{(t-r.turn):.0f} ms',21,navy,True,'rm')
            if mode==1:badge(x+w-166,y+h-50,f'{t:.2f} ms',navy)
            elif mode!=3:txt(x+w-22,y+h-26,f'{t:.2f} ms',20,navy,True,'rm')
        if mode in (4,5):
            stripe(x,r,t,j,mode==5)
            continue
        if mode==0:
            head='Two layers, both nearly flat'if not j else 'Two edges on the floor'
            sub='The top piece rests on the lower caplet.'if not j else 'Each caplet is standing on its narrow edge.'
        if mode==1:
            a,b=[(728.50,843.25),(382.75,399.25)][j]
            head='Approaching the inlet'if t<a else 'First center across the inlet'if t<b else 'Both centers across the inlet'
            sub=f'First at {a:.2f} ms    /    Second at {b:.2f} ms'
        if mode==2:
            head=('Jaws closing'if t<1058 else 'Stack held below the rays')if not j else ('Second caplet still above the first'if t<1100 else 'First check denied'if t<1480 else 'Second check denied'if t<1528.50 else 'Second caplet drops alongside'if t<1818 else 'Both caplets below the rays')
            if k==151:head='Turn allowed   /   3.30 mm jaw gap'
            sub=('Second center below rim height at 922.75 ms.' if not j else 'Second center below rim height at 1,528.50 ms.')
        if mode==3:
            head='One command    /    Two caplets'
            sub=f'Jaw gap   {gap:.2f} mm     /     Elapsed simulation time   {t:.2f} ms'
        txt(x,699,head,26,red if 'denied' in head else green)
        txt(x,748,sub,21,mu,False)
    draw.rectangle((0,808,W,H),navy)
    notes=['Both starts passed the turn check. At least one caplet in each pair protrudes beyond the dashed arc.',
           'Blue enters first. Gold follows before the jaws close. The two clocks advance independently.',
           'On the right, the second caplet blocks two checks. It rolls down beside the first while the jaws reopen.',
           'The clocks now start together at the turn command. Watch the two caplets rotate out of view of the inlet sensors.',
           'The dashed line marks the exit plane. A white dot tracks each center. The lower bar combines both silhouettes.',
           'The stacked pair keeps the plane blocked. Counting pulses alone would miss this double exit.']
    if mode==2 and k>=137:notes[2]='The rays now clear both pairs. Closed jaws and a clear path above the drum cannot prove single occupancy.'
    if mode==3 and k>=87:notes[3]='The exit plane is 32 mm below the shaft. The next view slows each replay to half a millisecond per frame.'
    if mode==4 and k>=72:notes[4]='The left signal stays blocked across both caplets. On the right there is a 14.50 ms gap between pulses.'
    txt(42,851,notes[mode],24,'white')
    sub=['End view at turn command    /    Enlarged ray markers    /    Dashed arc marks the drum envelope',
         'Side cutaway    /    Center crosses Y = −12.375 mm    /    0.25 ms samples    /    Near jaw and wall hidden',
         'End view    /    Jaw gap from the recorded positions    /    Combined beam signal updated every 10 ms',
         'End view    /    Angle from the recorded shaft position    /    Camera follows the pocket toward the outlet',
         'Simulated full-width light curtain    /    Sampled every 0.25 ms    /    Colored bars show when each body crosses the plane',
         'At turn command above    /    Outlet traces sampled every 0.25 ms below    /    Both runs triggered numerical overlap warnings'][mode]
    txt(43,899,sub,20,'#c5dfe5',False)
    txt(43,942,'MuJoCo simulation    /    Five caplets per run    /    Only the exiting pair is shown    /    Housing and end plates hidden    /    No physical sensor test',18,'#b0cfd9',False)
    return im

if __name__=='__main__':
    keys=[(0,0),(1,60),(2,92),(2,151),(3,64),(4,42),(4,86),(5,0)]
    if 'test' in sys.argv:
        out=Image.new('RGB',(1728,1944))
        for n,(m,k) in enumerate(keys):
            out.paste(frame(m,k).resize((864,486)),(n%2*864,n//2*486))
        out.save(D/'layout_270101_1509.png')
    else:
        frame(5,0).save(D/'double_270101_1509.png')
        pr=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','1','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'double_270101_1509.mp4')],stdin=subprocess.PIPE)
        total=0
        for m,end in enumerate([0,96,151,112,104,0]):
            for k in range(end+1):
                repeat={(0,0):50,(1,47):12,(1,70):14,(1,96):18,(2,49):11,(2,81):15,(2,94):11,(2,151):44,(3,59):13,(4,42):10,(4,88):14,(5,0):80}.get((m,k),1)
                b=frame(m,k).tobytes()
                for _ in range(repeat):pr.stdin.write(b)
                total+=repeat
            print('Chapter',m,total,flush=True)
        pr.stdin.close()
        assert pr.wait()==0

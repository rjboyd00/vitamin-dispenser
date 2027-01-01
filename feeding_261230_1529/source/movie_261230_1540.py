"""Orthographic projections of a single logged 3D path. No fitted keyframes."""
from feed_261230_1530 import *
import math
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
F=2
W,H=1440,960
S=8.5
navy='#102F41';ink='#183E54';teal='#007765';muted='#496B79';cloud='#E2EBEF'
red='#C64136';blue='#1757B1';pale='#BED1D9';gold='#FCBB37';gray='#829AA7'
a=np.genfromtxt(ROOT/'validation/tilted_raise28_261230_1539.csv',delimiter=',',skip_header=1)
b=np.genfromtxt(ROOT/'validation/tilted_raise_lock_261230_1539.csv',delimiter=',',skip_header=1)
assert np.array_equal(a[:251],b[:251])
assert len(a)==1751
obj=shape('raise28','H22')
lip=-11.775
@lru_cache(None)
def font(size,bold):
    t=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
    if not t.exists():t=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(t),size*F)
def frame(index):
    t,x,y,z,u,v,w,dy1,dz1,dy2,dz2=a[index]
    img=Image.new('RGB',(W*F,H*F),'#F3F7F8')
    d=ImageDraw.Draw(img)
    def xy(x,y):return (round(F*x),round(F*y))
    def textat(x,y,s,size=20,c=ink,bold=False,anchor='lm'):
        d.text(xy(x,y),s,font=font(size,bold),fill=c,anchor=anchor)
    def box(x1,y1,x2,y2,c):d.rectangle([xy(x1,y1),xy(x2,y2)],fill=c)
    def line(xs,c=ink,width=2):d.line([xy(*p) for p in xs],fill=c,width=round(width*F),joint='curve')
    def circle(x,y,r,c,edge=None,sz=2):d.ellipse([xy(x-r,y-r),xy(x+r,y+r)],fill=c,outline=edge,width=round(sz*F))
    def px(y):return 136+(y+74)*S
    # Equal scales in both projections. Clip the diagram below the contact surfaces.
    def sy(z):return 605-z*S
    def ty(x):return 724+x*S
    def pill(col,project,row,ghost=False):
        t,x,y,z,u,v,w=row[:7]
        c1,ds=(z,w) if project==sy else (x,u)
        h=(21.49-7.44)*.5
        p1=(px(y-h*v),project(c1-h*ds));p2=(px(y+h*v),project(c1+h*ds))
        rad=3.72*S
        def stroke(col,r):
            line([p1,p2],col,r*2)
            for p in [p1,p2]:circle(*p,r,col)
        stroke('#9DB1B9' if ghost else '#633A10',rad+1.7)
        stroke('#E1E9ED' if ghost else col,rad)
        if not ghost:
            circle(px(y),project(c1),4,navy)
            line([(px(y),project(c1)),p2],navy,1.6)
    box(0,0,W,94,navy)
    textat(34,32,'ONE CAPSULE    /    ORBITING FINGERS',18,'#8EE5D5',True)
    textat(34,65,'From a lower trough into the open drum',32,'white',True)
    textat(1408,34,f'{t:.3f} s   /   2.000 s',22,'white',True,'rm')
    textat(1408,66,'One-sixth speed    •    17 cycles per second',18,'#C4D9E2',False,'rm')
    box(0,94,t*W/2,100,'#12AA95')
    box(22,114,1039,515,'white');box(22,530,1039,905,'white')
    for yy in [-70,-60,-50,-40,-30,-20,-10,0,10]:
        line([(px(yy),163),(px(yy),498)],'#EDF2F5',1)
        line([(px(yy),580),(px(yy),880)],'#EDF2F5',1)
        textat(px(yy),888,str(yy),14,muted,False,'mm')
    textat(40,137,'SIDE    /    Inner edges of both rows',19,teal,True)
    textat(1011,137,'5 mm rise over 46.3 mm',17,muted,False,'rm')
    textat(40,553,'TOP    /    Cover hidden',19,teal,True)
    textat(1011,553,'Distance along the shaft (mm)',17,muted,False,'rm')
    for project in [sy,ty]:
        if project==sy:
            # Centerline section through the open pocket and fixed toe.
            for o in obj:
                if o['id'] not in (65,66,67):continue
                vals=sorted(set((q[1],q[2]) for q in o['vertices']))
                path=[(px(yy),sy(zz)) for yy,zz in [vals[0],vals[2]]]
                line(path,gray,5)
            line([(px(-73.2),sy(44)),(px(-73.2),sy(13))],gray,4)
            path=[(px(-20.775),sy(25.98)),(px(lip),sy(24)),(px(lip),sy(14)),(px(-20.775),sy(14))]
            d.polygon([xy(*q) for q in path],fill=pale)
            box(px(-11.475),sy(13.85),px(11.475),sy(11.8),gray)
            for s in (-1,1):box(px(s*11.5)-3,sy(22),px(s*11.5)+3,sy(13.85),gray)
            textat(px(0),sy(28),'Open pocket',17,ink,True,'mm')
        else:
            box(px(-73.2),ty(-13),px(-20.775),ty(13),'#EEF3F6')
            for side in (-1,1):
                line([(px(lip),ty(side*1.8)),(px(-20.775),ty(side*1.8))],gray,3)
                line([(px(lip),ty(side*4.425)),(px(-lip),ty(side*4.425))],gray,4)
            line([(px(-lip),ty(-4.425)),(px(-lip),ty(4.425))],gray,4)
        for m,color,sky,yd,zd in [(2,red,'#FADAD8',dy2,dz2),(1,blue,'#D2E4FA',dy1,dz1)]:
            for o in obj:
                if o['move']!=m:continue
                verts=o['vertices'];y1=px(verts[1][1]+yd);y2=px(verts[3][1]+yd)
                if project==sy:
                    a1,a2=sy(verts[1][2]+zd),sy(verts[3][2]+zd)
                    tip=sy(25.98+5*(verts[3][1]+23.825)/46.325+zd+1.8) if verts[3][1]<-23.826 else sy(16)
                    line([(y1,a1),(y2,a2),(y2,tip)],color,4)
                    if verts[1][1]<-70:line([(y1,a1),(y1,sy(16))],color,3)
                else:
                    top,bot=sorted((ty(verts[0][0]),ty(verts[4][0])))
                    box(y1,top,y2,bot,sky)
                    line([(y1,bot),(y1,top),(y2,top),(y2,bot),(y1,bot)],color,2)
                    line([(y1+1,top),(y1+1,bot)],color,5)
        pill(pale,project,b[index],True)
        curve=[(px(p[2]),project(p[3] if project==sy else p[1])) for p in a[max(0,index-180):index:2]]
        if len(curve)>1:line(curve,'#C79738',2)
        pill(gold,project,a[index])
    box(1053,114,1418,905,'white')
    textat(1078,149,'CIRCULAR DRIVE',18,teal,True)
    for j,(yd,zd,c) in enumerate([(dy1,dz1,blue),(dy2,dz2,red)]):
        cx,cy=1150+167*j,245
        circle(cx,cy,53,'#F2F6F8',pale)
        line([(cx,cy),(cx+yd*53/2.7,cy-zd*53/2.7)],c,6)
        circle(cx,cy,6,navy)
        circle(cx+yd*53/2.7,cy-zd*53/2.7,10,c)
        textat(cx,324,'Left' if not j else 'Right',19,c,True,'mm')
    textat(1078,368,'2.7 mm radius, 180° apart',21,navy,True)
    textat(1078,401,'2.8 mm clear gap between rows',19,muted)
    line([(1078,426),(1393,426)],cloud)
    textat(1078,462,'CAPSULE CENTER',18,teal,True)
    for j,(lab,val) in enumerate([('Advance',f'{y-a[250,2]:+.1f} mm' if t>=.5 else 'Settling'),('Height',f'{z:.1f} mm'),('Top-view angle',f'{math.degrees(math.atan2(abs(u),abs(v))):.1f}°')]):
        textat(1078,506+40*j,lab,19,muted);textat(1390,506+40*j,val,22,navy,True,'rm')
    line([(1078,621),(1393,621)],cloud)
    textat(1078,657,'SAME INITIAL DROP',18,teal,True)
    for j,(c,lab) in enumerate([(gold,'Moving halves'),('#D9E3E7','Locked halves')]):
        circle(1090,702+j*39,10,c,navy,1)
        textat(1115,702+j*39,lab,20,navy)
    textat(1078,797,'No pile or background shaking.',18,muted)
    textat(1078,828,'The drive starts at 0.50 s.',18,muted)
    textat(1078,859,'The pocket stays open.',18,muted)
    textat(28,934,'Selected simulated success    /    21.49 × 7.44 mm    /    70° starting angle    /    Display ends at 2 s of a 3.5 s trial.',19,ink)
    return img.resize((W,H),Image.Resampling.LANCZOS)
if __name__=='__main__':
    out=ROOT/'replay'/f'orbital_lift_{stamp()}'
    assert not out.with_suffix('.png').exists()
    frame(660).save(out.with_suffix('.png'))
    print(out,flush=True)
    with subprocess.Popen(['ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','50','-i','-','-an','-c:v','libx264','-preset','fast','-threads','3','-crf','17','-movflags','+faststart','-pix_fmt','yuv420p',str(out.with_suffix('.mp4'))],stdin=subprocess.PIPE) as v:
        for n in range(600):v.stdin.write(frame(round(n*1000/599)).tobytes())
        v.stdin.close()
        assert v.wait()==0

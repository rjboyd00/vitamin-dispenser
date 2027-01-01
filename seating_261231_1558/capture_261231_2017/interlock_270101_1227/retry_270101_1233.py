"""Cutaways with the same simulation clock, including holds at the decision instants."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'throat_270101_1212'))
import drum_270101_1213 as base
from drum_270101_1213 import Image, ImageDraw, Rotation, outline, points, font, text, poly, np, gzip, json, math, subprocess
W,H=1712,1072
ink='#103348';slate='#425d72';ok='#02715f';bad='#a3381e';gate='#8647b7';bg='#f7f8f4';panel='#e6eff1';rim='#165669';fill='#26aa99'
with gzip.open(D/'recovered_270101_1232.json.gz','rt')as f:runs=json.load(f)
class Cut:
    def __init__(self,run):
        self.meta=r=run['meta'];self.ev=np.array(run['ev']);self.frames=np.array(run['frames'])
        self.parts=[(p['id'],p['body'],p['kind'],np.array(p['xyz']))for p in run['parts']]
        self.smart=r['arm']=='signal';self.exit=[t for t in run['cross']if t>0]
    def draw(self,t,y):
        k=min(t,len(self.frames)-1);p=self.frames[k];e=self.ev[k]
        mx=Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix()
        def world(b,v):return v@mx[b].T+p[b,:3]
        def project(b,v,ax):
            loc=[730,y+239]if ax else [1080,y+239]
            return outline(world(b,v)[:,[ax,2]]*[4.42,-4.42]+loc)
        # Side. Render the open slot as the swept region in the cylinder and show the two add-on prisms.
        d=base.draw
        d.rectangle((665,y+142,795,y+336),fill=rim)
        slot=np.array([[i,j,z]for j in (-12.375,12.375)for i,z in [(-4.8,21.24),(4.8,21.24),(-3.35,12.95),(3.35,12.95),(0,22)]])
        poly(project(4,slot,1),'#fafdfa')
        for j,b,kind,v in self.parts:
            if j in (17,18,19,20,21):
                poly(project(b,np.minimum(v,[99,99,51]),1),'#b4c8d2','#90a6b1')
            if j in (24,25,26,50,51,52):poly(project(b,v,0),'#c2d4de')
            if j in (85,86):poly(project(b,v,1),'#dd7957','#a04628')
            if b in (2,3):poly(project(b,v,1),'#317f86' if b==2 else None,ink if b==2 else '#f68a45',2)
            if b==4 and kind!=5:
                if j!=120:poly(project(b,v,0),fill if j==121 else rim)
                if j in(120,121):poly(project(b,v,1),fill,ok)
        # Identify rotation when projected edges are occluded.
        a=math.degrees(math.atan2(mx[4,0,2],mx[4,2,2]))
        if a< -90:a+=360
        if abs(a)<.05:a=0.
        d.line(points(world(4,np.array([[0,0,-14],[0,0,-20]]))[:,[0,2]]*[4.42,-4.42]+[1080,y+239]),'#9edfd3',5)
        d.ellipse((1072,y+231,1088,y+247),fill=ink,outline='#87d6d1',width=2)
        for c in (730,1080):
            for off in range(-75,76,10):d.line((c+off,y+380,c+off+5,y+380),slate,2)
        for ax in (1,0):
            for j,b,kind,v in self.parts:
                if b<7 or not -33.5<p[b,2]<49:continue
                if ax==0 and (p[b,1]<-12.675 or p[b,1]>-2.175):continue
                poly(project(b,v,ax),base.colors[b-7],ink,2)
        for j,b,kind,v in self.parts:
            if b in (5,6):poly(project(b,v,0),gate,'#552682',2)
        # Beam samples are reported at the previous integrator substep, not estimated from the video.
        if self.smart:
            for x in range(665,795,7):d.line((x,y+140,x+3,y+140),'#cc2a30'if e[0]else '#008947',2)
        title='Sensor control'if self.smart else 'Fixed timing'
        text(50,y+47,title,31)
        text(51,y+91,('Brake on detection'if self.smart else 'Turn at 1.60 s'),21,slate,False)
        if self.smart:
            report='Feeding'if k<41 else 'Braking'if k<48 else 'Feed stopped'if k<110 else 'Retry 1 of 2'if k<148 else 'Retry 2 of 2'if k<186 else 'Turning'if k<259 else 'One exit'
        else:report='Feeding'if k<160 else 'Turn commanded'if k<166 else 'Drive stalled'
        text(50,y+152,report,25,ok if self.smart else bad if k>=160 else ink)
        text(51,y+207,'DELAYED CHECKS'if self.smart else 'TURN CHECK',15,slate)
        if self.smart:
            # Freeze indicators at last turn decision after approval.
            j=min(186,k)-self.meta['delay'];recent=self.ev[j-2:j+1]
            for m,label in enumerate(('Beam clear','Jaws closed')):
                text(51,y+244+38*m,label,17,ink,False)
                for h,sample in enumerate(recent):
                    val=bool(sample[4]) if m else not bool(sample[2])
                    x=213+30*h;yt=y+244+38*m
                    d.ellipse((x-10,yt-10,x+10,yt+10),fill=ok if val else bad)
                    if val:d.line((x-5,yt,x-1,yt+4,x+6,yt-4),'white',2)
                    else:d.line((x-5,yt,x+5,yt),'white',2)
            text(51,y+343,'Last three readings'if k<186 else 'Checks at approval',16,slate)
        else:
            text(51,y+247,'No sensor veto',21,ink,False)
            text(51,y+342,'Run ended at 2.66 s'if k==266 else 'Stairs keep moving',16,slate)
        text(1344,y+50,'ACTUAL JAW GAP',15,slate)
        text(1344,y+92,f'{e[1]:.2f} mm',31,gate)
        text(1344,y+154,'DRUM ANGLE',15,slate)
        text(1344,y+194,f'{a:.1f}°',30,rim)
        text(1344,y+256,'TABLETS OUT',15,slate)
        n=sum(100*z<=k for z in self.exit)
        text(1344,y+309,str(n),48,ok if n else ink)
        if self.smart and k>=291:text(1400,y+312,'Checks passed',18,ok)
views=list(map(Cut,runs))
def frame(k):
    im=Image.new('RGB',(W,H),bg);d=base.draw=ImageDraw.Draw(im)
    text(39,30,'DRUM CONTROLS   /   IDENTICAL FIVE-TABLET START   /   ROUND 9 mm   /   REPEAT 20',17,ok)
    text(38,75,'What happens when the jaws cannot close?',39)
    text(1664,52,f'{k/100:.2f} s',36,ink,True,'rm')
    for x,h in [(47,'CONTROL'),(367,'SIDE   /   FEED AND POCKET'),(933,'END   /   MOVING JAWS'),(1345,'MECHANISM')]:text(x,122,h,16,slate)
    for i,view in enumerate(views):
        y=139+i*411
        d.rounded_rectangle((26,y,1683,y+399),15,fill=panel)
        for x in (327,867,1304):d.line((x,y+20,x,y+379),'#c4d8db',2)
        view.draw(k,y)
    d.rectangle((0,958,W,H),fill=ink)
    messages=[(0,'Follow the pink tablet. The same drum, shelf and jaws run on different control schedules.'),(41,'The lower controller detects a tablet. Its stairs brake over 70 ms while the upper feed keeps moving.'),(110,'First check at 1.10 s failed. The beam was blocked and the jaws were still apart. The controller reopens them.'),(118,'The lower drum rocks gently. The pink tablet settles into the shelf.'),(148,'Second check at 1.48 s failed. The gap was 3.30 mm, but only two of three delayed readings showed closure.'),(160,'The upper drum started turning with an 8.53 mm gap. Below, the jaws reopen for the second retry.'),(186,'All three checks now agree. The lower drum turns with the pink tablet in the slot.'),(233,'The tablet rotates toward the outlet. The upper drum remains near its loading position.'),(259,'The pink tablet crosses the outlet. The upper drum finishes without a release.'),(291,'This was the only full pass in 45 signal trials with retries. Two of the 45 ended in numerical errors.')]
    text(37,995,next(t for start,t in reversed(messages)if k>=start),23,'white')
    text(37,1041,'Selected simulation   /   62.5 µs step   /   10 ms samples   /   20 ms sensor delay   /   Time slowed with pauses   /   Near walls hidden   /   Sensor errors assumed',18,'#c5dce5',False)
    return im
if __name__=='__main__':
    if 'show'in sys.argv:
        for k in (110,148,160,186,291):frame(k).save(D/f'retry_{k}_270101_1233.png')
    else:
        out=D/'retry_270101_1233.mp4'
        enc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
        for k in range(26,293):
            enc.stdin.write(frame(k).tobytes()*{26:28,41:22,110:46,148:52,160:48,186:40,266:26,292:68}.get(k,1))
        enc.stdin.close();assert enc.wait()==0

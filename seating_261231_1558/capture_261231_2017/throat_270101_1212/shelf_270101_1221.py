"""Paired orthographic cuts from the same timestamp for each first request."""
from drum_270101_1213 import *
import drum_270101_1213 as pen
D=Path(__file__).resolve().parent
with gzip.open(D/'shelf_trace_270101_1221.json.gz','rt')as f:runs=json.load(f)
navy='#15384c';pale='#e8f1f2';mint='#21a795';slate='#537184';red='#c0452a'
def tile(r,ms,ax):
    img=Image.new('RGB',(540 if ax else 430,274),pale)
    pen.draw=ImageDraw.Draw(img);p=np.array(r['frames'][ms//5])
    rot=Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix()
    def project(b,v):
        xyz=np.array(v)@rot[b].T+p[b,:3]
        return outline(xyz[:,[ax,2]]*[10.6,-10.6]+[328 if ax else 215,386])
    for g in r['parts']:
        i,b=g['id'],g['body'];v=g['xyz']
        if ax:
            if i in [17,18,19,20,21]:poly(project(b,v),'#b4cbd3','#90afbb')
            if b in (2,3):poly(project(b,v),'#759ba8'if b==2 else None,slate)
            if i in (111,115,119):poly(project(b,v),navy)
            if i in (85,86):poly(project(b,v),'#df6548',red)
            if i in (120,121):poly(project(b,v),mint,teal)
        else:
            if i in [24,25,26,50,51,52]:poly(project(b,v),'#c8d9df')
            if b==4 and g['kind']!=5 and i!=120:poly(project(b,v),mint if i==121 else navy)
    for g in r['parts']:
        b=g['body']
        if b<7 or (not ax and (p[b,1]<-12.375 or p[b,1]>-2.175)):continue
        poly(project(b,g['xyz']),colors[b-7],ink,2)
    if not ax:
        for g in r['parts']:
            if g['body'] in (5,6):poly(project(g['body'],g['xyz']),gate,'#56277f',2)
        # Dashed ticks mark the desired opening.
        for sign in [-1,1]:
            x=round(215+sign*1.65*10.6)
            for y in range(71,157,9):pen.draw.line((x,y,x,y+4),fill='#402052',width=2)
    return img
def frame(ms):
    im=Image.new('RGB',(1620,1120),bg)
    pen.draw=ImageDraw.Draw(im)
    text(36,31,'ROTATING L-SHAPED INSERT   /   FIVE 9 mm ROUND TABLETS   /   TARGET JAW GAP  3.30 mm',17,teal)
    text(34,81,'Can the gate close on one tablet?',42)
    text(1580,44,f'{ms/1000:.3f} s',34,navy,True,'rm')
    text(1580,82,'Turn command'if ms==1600 else 'Simulation time',17,gray,True,'rm')
    text(37,136,'SIDE   /   FIXED STOP ABOVE THE ROTATING INSERT',16,gray)
    text(595,136,'END   /   JAW TIPS AND TARGET MARKS',16,gray)
    text(1055,136,'GAP AT 1.60 s   /   WHOLE-RUN OUTCOME',16,gray)
    for k,r in enumerate(runs):
        meta=r['meta'];y=158+k*288
        for ax,x in [(1,35),(0,592)]:im.paste(tile(r,ms,ax),(x,y))
        pen.draw=ImageDraw.Draw(im)
        pen.draw.rounded_rectangle((1039,y,1586,y+273),12,fill='#edf0ed')
        text(1062,y+31,'START '+meta['rep'],17,gray)
        text(1563,y+40,f"{float(meta['gap_160']):.2f} mm",30,red if k!=2 else teal,True,'rm')
        text(1062,y+82,['Drive stalled','Follower entered','One tablet held'][k],29)
        lines=[['Two tablets stand on edge.','The drum ended at 5.3° with no exit.'],['A second tablet rests on the first.','One exited, but the gate missed its target.'],['The jaws reached the target. One exited.','Earlier stair contact triggered a warning.']][k]
        for j,t in enumerate(lines):text(1062,y+130+j*31,t,21,ink,False)
        text(1062,y+230,['No full turn','Follower check failed','0.388 mm overlap at 0.447 s'][k],18,red)
    pen.draw.rectangle((0,1024,1620,1120),fill=navy)
    for x,col,tag in [(35,'#f18160','Fixed stop'),(249,'#54e7ce','Rotating shelf and end block'),(653,'#d7a1fc','Sliding jaws')]:
        pen.draw.rounded_rectangle((x,1044,x+25,1064),4,fill=col);text(x+37,1054,tag,20,'white')
    text(1580,1054,'Model 2074    /    62.5 µs solver step',18,'white',True,'rm')
    text(35,1091,'Simulated cutaways. The side hides the jaws. The end view omits the rear block and shows tablet centers in the open span. Overlap is a solver warning.',18,'#d1e1e8',False)
    return im
if __name__=='__main__':
    frame(1600).save(D/'shelf_270101_1221.png')
    if 'video'in sys.argv:
        proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1620x1120','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(D/'shelf_270101_1221.mp4')],stdin=subprocess.PIPE)
        for ms in [*range(600,1450,10),*range(1450,1601,5)]:
            proc.stdin.write(frame(ms).tobytes()*(94 if ms==1600 else 1))
        proc.stdin.close();assert proc.wait()==0

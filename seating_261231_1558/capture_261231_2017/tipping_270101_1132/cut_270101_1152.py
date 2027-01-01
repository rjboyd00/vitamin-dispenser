"""Edit the annotated film from selected prior recordings and measured 3D poses."""
from film_270101_1147 import *
from speech_270101_1150 import work
import math, wave, io
story=[["The current design","Walk, flatten, release","01  /  Current cutaway","The two colored rails take turns lifting tablets. The red roller tips the leader flat, and the green floor slides away under it.","now",0,1,"Model 9013   •   Five tablets   •   Seed 602"],["The first idea","One pocket in a drum","02  /  Concept animation","We started with an upside-down bottle and a rotating pocket. The hard part was getting exactly one capsule into that pocket every time.","drum_cycle_",0,7.7,"Early geometry   •   Intended motion"],["Filling the pocket","A pile can hold itself up","03  /  Bottle feed","Watch the neck of the bottle. One capsule can wedge across the opening. We tried slopes, vibration, axial motion, and a sweeper.","timed_feed_",2,14.5,"Two early feeds   •   Same starting fill"],["The walking staircase","Your staggered teeth","04  /  Opposing rails","Your sketch suggested a way to move pills uphill. We offset the teeth and put the rails half a cycle apart. Tooth spacing changed how far the same capsule traveled.","pitch_261231_1441",0,14.8,"Four pitches   •   One capsule per track"],["Managing the pile","A shelf at the inlet","05  /  Supply","A pile behaves differently from one capsule. We varied the shelf on each side of the hopper to control how many tablets reached the stairs together.","hopper_pair_",1.2,15.2,"Original wings and one raised ledge"],["The turning point","Four tablets, one request","06  /  Drum failure","Here, four tablets escaped during a single drum cycle. That failure pushed us toward a pocket where we could hold the next tablet back before opening the floor.","four_exits_",4.4,14.8,"One failure example   •   Earlier drum"],["Separating the faults","What if it is already seated?","07  /  Discharge fixture","We tested the pocket separately. Across three starts for each of 311 models, the flat sliding floor cleared 931 of 933 trials. Two placements started with overlapping parts.","release",0,1,"Example comparison   •   Tests 09 and 12"],["Resetting the gate","The next tablet matters","08  /  Holdback","Look at the purple pad on the second request. The original pad leaves two tablets together. A shorter, tilted pad with more travel separates them in this run.","reset",0,1,"Model 9013   •   Same starting pile"],["Crossing the gap","Three fingers per side","09  /  Transfer","We saw thin tablets slip underneath the end of the staircase. Three narrow fingers on each side bridge the gap. We also smoothed the first two teeth to reduce trapping.","comb",0,1,"Cutaway   •   Fixed fingers and moving rails"],["Finding the jam","An upright triangle","10  /  Guide failure","One triangle stands almost perfectly upright. Other tablets crowd in behind it. The group stalls under the roller before the leader reaches the pocket.","jam",0,1,"Model 9013   •   Five tablets   •   Seed 601"],["Turning the tablet","Give the roller more reach","11  /  Controlled comparison","We placed a tablet on its edge. With no roller, none of 25 matched starts arrived flat. With the longer roller, 24 arrived flat and 21 passed the full check.","edge",0,1,"Same starting pose   •   62.5 µs steps"],["Beyond triangles","A different shape changes the test","12  /  Shape panel","We tried 22 shape families, including capsules, diamonds, and teardrops. A clean first release does not tell us whether the next two requests will work.","shapes",0,1,"Selected first requests   •   Shape proxies"],["Testing the result","A promising lead","13  /  Matched trials","Both rollers passed 167 first requests. The longer roller finished ten more complete sequences, but the estimated difference still includes zero. We have not proved an improvement.","chart",0,1,"41 models   •   Three starts   •   Two loads"],["What I would build","Start with the guide","14  /  Next experiment","I would test the short and long rollers on the same clear guide. Film upright triangles and measure where they stop. The complete dispenser still needs physical validation.","finish",0,1,"Simulation only   •   No bench results"]]
T='270101_1145'
catalog=json.loads(next(root.glob('catalog_*.json')).read_text())
fps=20;W,H=1440,810; w,h=932,536
C='#0d3142';F='#ecf2f3';green='#067c77';gold='#ffc353'
def old(name):return root/next(x['path'] for x in catalog if Path(x['path']).name.startswith(name))
def audio(i):
    fn=work/('jam_270101_1151.aiff' if i==9 else f'speech{i+1:02}_270101_1150.aiff')
    voice=subprocess.check_output(['ffmpeg','-v','error','-i',str(fn),'-ar','24000','-ac','1','-f','s16le','pipe:1'])
    samples=np.frombuffer(voice,'<i2')
    assert len(samples)>24000 and abs(samples.astype('i4')).max()>500
    a=np.pad(samples,(7200,14400))
    return np.pad(a,(0,(-len(a))%1200))
def wrapped(s,size,width,bold=False):
    lines=[];line='';face=font(size,bold)
    for word in s.split():
        test=(line+' '+word).strip()
        if face.getlength(test)>width:lines.append(line);line=word
        else:line=test
    return lines+[line]
facts=[
('18 cycles / s','The rails are half a cycle apart.'),
('One cavity','Gravity fills it from above.'),
('At the neck','Check whether the next capsule can fall.'),
('4, 5, 6, or 8 teeth','Same track length and drive timing.'),
('Same pile','Five pieces begin above each outlet.'),
('4 exits in 23 ms','A count at the outlet can merge several pieces.'),
('931 / 933','Near-pocket tests of the flat floor. The two examples at right compare a slide and a hinge.'),
('Same starting pose','First the original pad, then the tilted one. Watch the second request.'),
('0.90 mm fingers','The dark fingers reach into slots between moving teeth.'),
('Almost 90°','The leading tablet stays on its edge, short of the purple pad.'),
('24 / 25 arrive flat','Starts with overlap were excluded before comparing the designs.'),
('22 shape families','Three examples are shown here.'),
('+4.1 points','95% interval for the difference, from −2.4 to +11.0 percentage points.'),
('Bench comparison','Same slope, feed, tablet, and surface. Change the roller length.')]
def page(i):
    title,head,chapter,caption,_,__,___,source=story[i]
    img=Image.new('RGB',(W,H),'#fbfaf6');d=ImageDraw.Draw(img)
    text(d,48,47,'OPEN VITAMIN DISPENSER',22,C,True)
    text(d,W-48,47,'DESIGN STUDY     /     SIMULATION',17,dim,True,'rm')
    d.line((48,85,W-48,85),fill='#c4d4d8',width=2)
    text(d,49,135,chapter.upper(),18,green,True)
    lines=wrapped(head,43,350,True)
    assert len(lines)<=4
    for j,l in enumerate(lines):text(d,47,200+j*48,l,43,C,True)
    d.line((48,409,108,409),fill=green,width=5)
    a,b=facts[i];text(d,48,458,a,28,green,True)
    for j,l in enumerate(wrapped(b,22,342)):text(d,48,506+j*29,l,22,dim)
    text(d,441,651,source,19,dim)
    d.rectangle((0,688,W,H),fill=C)
    lines=wrapped(caption,25,1340)
    assert 0<len(lines)<=3
    for j,l in enumerate(lines): text(d,49,748+(j-.5*(len(lines)-1))*32,l,25,'#ffffff')
    return img
def movie(p,start,end,n):
    # Retimed older movies retain the original on-screen simulation clock.
    speed=(n/fps)/(end-start)
    cmd=['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(start),'-i',str(p),'-an','-filter_threads','1','-vf',f'trim=duration={end-start},setpts={speed}*(PTS-STARTPTS),fps=20,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0xecf2f3,tpad=stop_mode=clone:stop_duration=2','-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    for k in range(n):
        b=proc.stdout.read(w*h*3)
        if len(b)!=w*h*3:raise RuntimeError((p,k,n))
        yield Image.frombytes('RGB',(w,h),b)
    assert proc.wait()==0
def box(name,img,left=16,top=16,color=C):
    d=ImageDraw.Draw(img);width=int(font(18,True).getlength(name))+32
    d.rounded_rectangle((left,top,left+width,top+36),radius=8,fill=color)
    text(d,left+16,top+18,name,18,'white',True)
def graph(p):
    img=Image.new('RGB',(w,h),F);d=ImageDraw.Draw(img)
    text(d,44,45,'Complete sequences passing all checks',29,C,True)
    text(d,44,89,'246 sequences per roller    /    62.5 µs physics step',21,dim)
    for j,(label,count,color) in enumerate([('Original',97,'#748b9b'),('Extended',107,green)]):
        y=158+112*j
        text(d,44,y,label,23,C,True)
        text(d,w-45,y,f'{count} / 246     •     {count/246:.1%}',24,color,True,'rm')
        d.rounded_rectangle((44,y+29,w-45,y+55),12,fill='#d4e3e4')
        d.rounded_rectangle((44,y+29,44+(w-89)*count/246*min(1,.06+p*4),y+55),12,fill=color)
    text(d,44,398,'First requests alone',21,C,True)
    text(d,44,437,'Both designs passed 167 of 246.',26,green,True)
    text(d,44,491,'Two consecutive passes from two tablets or three from five.',19,dim)
    return img
def scene(i,n):
    name,a,b=story[i][4:7]
    if name.endswith('_') or name.startswith('pitch_'):
        yield from movie(old(name),a,b,n);return
    if name=='release':
        for j,z in enumerate(['09','12']):
            yield from movie(next(root.glob('releases_*/release'+z+'_*.mp4')),0,6,n//2 if not j else n-n//2)
        return
    if name=='chart':
        for k in range(n):yield graph(k/n)
        return
    if name=='reset':
        views=[]
        for label in ['current','tilt']:
            with gzip.open(next(root.glob('reset_*/pull_tri_'+label+'_*.json.gz')),'rt')as f:r=json.load(f)
            views.append(View(r,az=8,el=28,center=(0,30,8),span=67))
    elif name=='comb':views=[View(0,az=11,el=64,center=(0,-29,28),span=53)]
    elif name=='jam':views=[View(2,az=8,el=52,center=(0,6,19),span=78)]
    elif name=='edge':views=[View(read(pl[x-1]),az=11,el=30,center=(0,14,13),span=85)for x in [130,126]]
    elif name=='shapes':views=[View(read(pl[x-1]),az=9,el=40,center=(0,10,15),span=126) for x in [135,141,150]]
    elif name=='finish':views=[View(x,az=10,el=38,center=(0,15,15),span=79) for x in [1,0]]
    else:views=[View(0,az=16,el=35,center=(0,-8,19),span=160)]
    for k in range(n):
        p=k/n;idx=int(p*len(views));frac=p*len(views)-idx
        v=views[idx];label='';last=v.run['frames'][-1][0]
        if name=='reset':
            ms=950+(last-950)*min(1,frac*1.08)
            label=('Original pad','Tilted pad')[idx]+('    /    Request 2' if ms>=v.run['second'] else '    /    Reset')
        elif name=='now':ms=750+1310*min(1,frac*1.05)
        elif name=='comb':ms=823+430*frac
        elif name=='jam':ms=1010+1850*frac
        elif name=='edge':
            ms=1650*frac;label=('No roller','Extended roller')[idx]
        elif name=='shapes':
            ms=825+(last-825)*frac;label=('Capsule','Diamond','Teardrop')[idx]
        elif name=='finish':
            ms=1120+380*frac;label=('Original roller','Extended roller')[idx]
        else:raise KeyError(name)
        frame=Image.new('RGB',(w,h),F)
        composite(frame,v.frame(ms,w,h,1,10),0,0,3)
        if label:box(label,frame)
        box(f'{ms/1000:.2f} s',frame,w-122,h-52,color='#335469')
        yield frame
def build(i):
    n=len(audio(i))//1200;bg=page(i)
    path=work/f'part{i+1:02}_270101_1152.mp4'
    if path.exists():return
    if i!=3:
        src=work/f'part{i+1:02}_270101_1151.mp4'
        if src.exists():
            path.hardlink_to(src)
            return
    proc=raw(path,W,H,fps,17)
    try:
        for k,image in enumerate(scene(i,n)):
            out=bg.copy();out.paste(image,(438,104))
            d=ImageDraw.Draw(out);d.rectangle((0,803,round((i+k/n)*W/len(story)),809),fill=gold)
            proc.stdin.write(out.tobytes())
        assert k+1==n
    finally:
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError(i)
    print(i+1,n,flush=True)
def finish():
    narr=work/'speech_270101_1151.wav'
    listing=work/'parts_270101_1151.txt'
    listings=[];chapter=[];tr=[];time=0
    with wave.open(str(narr),'wb') as out:
        out.setparams((1,2,24000,0,'NONE','not compressed'))
        for i,z in enumerate(story):
            a=audio(i);out.writeframes(a.tobytes())
            listings.append("file 'part%02d_270101_1152.mp4'"%(i+1))
            end=time+len(a)//24
            chapter.append(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={time}\nEND={end}\ntitle={z[0]}')
            tr.append('### %d:%02d  %s\n\n%s\n'%(time//60000,(time//1000)%60,z[0],z[3]))
            time=end
    listing.write_text('\n'.join(listings))
    meta=work/'chapters_270101_1151.txt';meta.write_text(';FFMETADATA1\n'+'\n'.join(chapter))
    (root/'transcript_270101_1151.md').write_text('# Open vitamin dispenser\n\nNarrated simulation walkthrough with a synthesized voice. Times are minutes and seconds.\n\n'+'\n'.join(tr))
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-f','concat','-safe','0','-i',str(listing),'-i',str(narr),'-i',str(meta),'-map','0:v','-map','1:a','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','112k','-movflags','+faststart',str(root/('tour_'+T+'.mp4'))],check=True)
    print('Total',time/1000)
if __name__=='__main__':
    with get_context('spawn').Pool(5)as pool:pool.map(build,range(len(story)))
    finish()

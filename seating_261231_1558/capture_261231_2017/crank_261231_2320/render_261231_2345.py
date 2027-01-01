"""Render the replay's projected rigid-body coordinates to a portable video."""
from pathlib import Path
import subprocess,json,functools
from PIL import Image, ImageDraw, ImageFont
D=Path(__file__).resolve().parent
video=D/'lip_comparison_261231_2345.mp4'
js=(D/'transfer_replay_261231_2345.html').read_text().split('<script>')[1].split('</script>')[0]
engine=js.split('function panel')[0].replace('const clips=', 'const clips=')
engine+="""
for (let mode=0;mode<=2;mode++){
 let clip=clips[mode]
 for(let i=0;i<313;i++){
 const f=clip.frames[i],pill=clip.pill.map(p=>turn(p,f)),parts=f[0]>=clip.switch?clip.after:clip.before
 let plan=parts.map((p,j)=>hull(p.map(([x,y,z])=>[x,y+(j<3?f[8]:j>=6&&j<=9?f[10]:0)])))
 let section=[0,1,2,5,3,4].map(j=>slice(parts[j],-5.8).map(([y,z])=>[y+(j<3?f[8]:0),z+(j<3?f[9]:0)]))
 console.log(JSON.stringify([f,plan,hull(pill.map(p=>p.slice(0,2))),section,slice(pill,-5.8),hull(pill.map(p=>[p[0],p[2]]))]))
 }}
"""
frames=[json.loads(v) for v in subprocess.check_output(['node'],input=engine,text=True).splitlines()]
assert len(frames)==939
@functools.lru_cache(None)
def font(sz,bold=False):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold'if bold else '')+'.ttf',sz)
ink='#0e2932';white='#eefaf5';teal='#147f80';coral='#ff9074';gold='#ffca76'
def text(d,x,y,s,sz=18,color=white,strong=False):
    d.text((x,y),s,fill=color,font=font(sz,strong))
def scene(mode,j):
    img=Image.new('RGB',(1440,810),ink);draw=ImageDraw.Draw(img)
    text(draw,42,24,'STAIRCASE TRANSFER     /     TRIANGLE 9013     /     3D CONTACT REPLAY',17,'#92d9d2',True)
    text(draw,42,58,'Can a lower ramp prevent the wedge?' if mode==1 else 'Will it release a tablet that is already wedged?',34,white,True)
    text(draw,1260,58,'%.3f s'%(frames[j][0][0]/1000),28,gold,True)
    for col,fi in enumerate((j,mode*313+j)):
        x=42+col*690
        f,plan,p,sec,c,face=frames[fi]
        text(draw,x,130,'Original ramp' if not col else ('Lower by 0.5 mm at 2.10 s'if mode==1 else 'Lower by 1.65 mm at 2.31 s'),24,white,True)
        text(draw,x,177,'TOP VIEW    /    feed to the right',16,'#add0d4',True)
        def panel(polys,pill,section):
            im=Image.new('RGB',(660,192 if section else 130),'#163743')
            d=ImageDraw.Draw(im)
            def pts(poly):
                if section:return [(330+(a+24)*22,92-(b-30)*22)for a,b in poly]
                return [(7+(b+47)*4.8,65-a*3.5)for a,b in poly]
            for i,face in enumerate(polys):
                walk=i<3 or not section and 6<=i<=9
                if len(face)>=3:d.polygon(pts(face),fill=teal if walk else '#527080',outline='#83bfbf'if walk else '#b6cbd4')
            if not section:d.line((61,85,191,85),fill=gold,width=2)
            if len(pill)>=3:d.polygon(pts(pill),fill=gold,outline='#fff5cc',width=2)
            elif section:text(d,14,16,'Tablet outside this section',19,gold)
            if section and f[13]>.0001 and f[14]>.0001:d.ellipse((253,12,406,165),outline=coral,width=3)
            img.paste(im,(x,385 if section else 203))
        panel(plan,p,False)
        text(draw,x+500,177,'END VIEW',16,'#add0d4',True)
        draw.rectangle((x+478,203,x+660,332),fill='#214450')
        draw.polygon([(x+569+(a-f[1])*6.5,268-(b-f[3])*6.5) for a,b in face],fill=gold,outline='#ffedc2',width=2)
        text(draw,x,353,'SECTION    /    5.8 mm left of center',16,'#add0d4',True)
        panel(sec,c,True)
        pinch=f[13]>.0001 and f[14]>.0001
        text(draw,x,593,'Two-sided contact' if pinch else 'Past the lip' if f[2]>-15 else 'Approaching the transfer',21,coral if pinch else '#a7e4dc',True)
        text(draw,x+423,593,'Shaft   %4.1f rev/s'%(f[12]/6.283185),20,white,True)
    draw.line((42,655,1392,655),fill='#48646b',width=5);draw.line((42,655,42+1350*j/312,655),fill=gold,width=5)
    tick=42+1350*((2100 if mode==1 else 2310)-2030)/624
    draw.line((tick,643,tick,667),fill=white,width=3)
    text(draw,42,696,'Moving teeth',19,'#87dcd9',True);text(draw,227,696,'Fixed ramp',19,'#b7cadd',True);text(draw,404,696,'One tracked tablet',19,gold,True)
    text(draw,704,696,'At 2.33 s the original traps a 4.4 mm edge in a 4.28 mm gap.',19,white)
    text(draw,42,750,'The end view follows one tablet. The other four are hidden. The white marker shows when the ramp geometry changes.',19,'#c9dadd')
    return img
if __name__=='__main__':
    assert not video.exists()
    p=subprocess.Popen(['/opt/homebrew/bin/ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1440x810','-r','30','-i','pipe:0','-c:v','libx264','-threads','3','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
    for mode in (1,2):
        for j in [0]*16+list(range(313))+[312]*32:
            im=scene(mode,j)
            if mode==1 and j==150:im.save(D/'wedge_261231_2345.png')
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert not p.wait()

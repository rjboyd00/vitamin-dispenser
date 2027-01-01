"""Render the two sensor-operated shelf layouts using the offline viewer's own projection."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from tempfile import TemporaryDirectory
import subprocess,datetime,sys
HERE=Path(__file__).resolve().parent
S=2
W,H=1740,1020
navy='#102F41';muted='#4b6675';teal='#006C65';mint='#84DFD4';rust='#B44821'
pale='#EDF3F5';white='#FFFFFF'
img=Image.new('RGB',(S*W,S*H),pale);d=ImageDraw.Draw(img)
def txt(x,y,str_,size,color=navy,bold=False,anchor='la',limit=None):
    font=ImageFont.truetype(str(Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')),S*size)
    if limit: assert d.textlength(str_,font=font)<=limit*S,(str_,limit)
    d.text((S*x,S*y),str_,font=font,fill=color,anchor=anchor)
def rect(x,y,w,h,color):d.rectangle((x*S,y*S,(x+w)*S,(y+h)*S),fill=color)
def line(points,color,width=2):d.line([(S*x,S*y) for x,y in points],fill=color,width=width*S)
def arrow(a,b,y):
    line([(a,y),(b,y)],rust)
    for x,direction in [(a,1),(b,-1)]:
        line([(x+direction*7,y-5),(x,y),(x+direction*7,y+5)],rust)
def copy_raw(src,x,y,w,h):
    a=Image.frombytes('RGBA',(S*w,S*h),src.read_bytes())
    img.paste(a,(S*x,S*y),a)
def render(dest):
    code="""const fs=require('node:fs');
    const input=fs.readFileSync(process.argv[1],'utf8').split('<script id="viewer">')[1].split('/*UI*/')[0];
    eval(input+`
    for(const [i,arm] of ['vee12_low2_r80_z45','side12_low2_r45_z45'].entries()){
      const model=data.models.find(r=>r.id===arm),dr=new Drawing(model,data.blanks);
      for(const [k,w,h] of [['all',900,1140],['groove',660,992]]){
         view(k);pose.blanks=k==='all';pose.seconds=0;
         if(k==='groove'){pose.angle=-90;pose.tilt=0;presets.groove=[-90,0,-54,35,47,74]}
         const buf=new Uint8ClampedArray(4*w*h);
         dr.render(w,h,buf);
         fs.writeFileSync(process.argv[2]+'/'+i+k+'.rgba',buf);
      }
    }`);"""
    subprocess.run(['node','-e',code,str(HERE/'dispenser_viewer_261231_1234.html'),str(dest)],check=True)
rect(0,0,W,127,navy)
txt(36,19,'OPEN DISPENSER   /   RESERVOIR GEOMETRY',21,mint,True)
txt(36,52,'Two ways to stage capsules above the stairs',47,white,True,limit=1240)
txt(W-36,23,'SIMULATED MECHANISMS',20,mint,True,'ra')
txt(W-36,65,'Same 12 mm opening',28,white,True,'ra')
with TemporaryDirectory(dir=HERE) as dirname:
    p=Path(dirname);render(p)
    for n,(title,sub,cap,gap) in enumerate([
       ('Centered V','Two wings direct capsules toward the middle.',80,(-6,6)),
       ('Side shelf','One wing directs capsules toward the side wall.',45,(-16,-4))]):
        x=22+858*n
        rect(x,149,838,713,white)
        txt(x+23,163,title,34,navy,True)
        txt(x+23,212,sub,22,muted,False,limit=785)
        rect(x+20,252,796,2,'#dae6eb')
        txt(x+23,270,'ASSEMBLY',17,teal,True)
        txt(x+468,270,'END VIEW',17,teal,True)
        copy_raw(p/f'{n}all.rgba',x+4,282,450,570)
        px=x+467;py=310
        copy_raw(p/f'{n}groove.rgba',px,py,330,496)
        scale=496/74
        a,b=[px+165+xx*scale for xx in gap]
        y=py+57
        txt((a+b)/2,y-35,'12 mm',21,rust,True,'ma')
        arrow(a,b,y)
        for i,end in enumerate((a,b)):
            deep=35 if n==1 and i==0 else 48
            line([(end,y+7),(end,py+248+(35-deep)*scale-3)],rust,1)
        txt(px+165,818,f'Up to {cap}% of rail motion',21,rust,True,'ma',limit=326)
rect(0,885,W,H-885,white)
txt(34,900,'Shared drive',24,navy,True)
txt(208,902,'18 Hz inclined orbit    /    6 mm rise    /    30 mm bottle opening    /    No separate shaker',23,teal,True)
txt(34,944,'Orange shelves borrow motion from the blue and teal rails through a proposed sensor-controlled clutch. The clutch is omitted.',22,navy,False,limit=W-75)
txt(34,979,'The blanks show one starting fill. The shelf openings match, but their positions and maximum travel differ. No hardware test has been run.',21,muted,False,limit=W-75)
out=HERE/datetime.datetime.now().strftime('comparison_%y%m%d_%H%M.png')
if out.exists():raise FileExistsError(out)
img.resize((W,H),Image.Resampling.LANCZOS).save(out)
print(out)

"""Draw the paired uncertainty intervals directly from audit outputs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,sys
root=Path(__file__).resolve().parent
def table(stem):
    with (root/f'{stem}_270101_1550.csv').open()as f:return list(csv.DictReader(f))
def find(rows,**keys):
    match,=[r for r in rows if all(r[k]==v for k,v in keys.items())]
    return match
def draw():
    changes=table('changes');door=table('door');drum=table('drum');opened=table('release')
    scale=2
    img=Image.new('RGB',(scale*1440,scale*915),'#f6f7f4')
    canvas=ImageDraw.Draw(img)
    title='#132d3c';teal='#006a62';gold='#a74b15';muted='#47606b';grid='#ced9dc'
    def text(x,y,msg,size=20,ink=title,bold=False,anchor='lm'):
        font=ImageFont.truetype('Arial Bold.ttf' if bold else 'Arial.ttf',size*scale)
        box=canvas.textbbox((scale*x,scale*y),msg,font=font,anchor=anchor)
        assert box[0]>=0 and box[2]<=img.width,(box,msg)
        canvas.text((scale*x,scale*y),msg,fill=ink,font=font,anchor=anchor)
    def line(x,y,z,w,c=grid,width=1):
        canvas.line([scale*v for v in (x,y,z,w)],fill=c,width=width*scale)
    def point(x,y,c):
        canvas.ellipse(tuple(scale*v for v in (x-6,y-6,x+6,y+6)),fill=c)
    text(48,41,'DISPENSER    /    SIMULATION STUDY',17,teal,True)
    text(48,91,'Does slowing one part preserve reliability?',42,title,True)
    text(48,139,'Each change uses the same starts as its own control. Compare speeds within each section.',23,muted)
    text(48,197,'Motion change',20,title,True)
    text(422,197,'Passes',20,title,True)
    text(675,197,'Change in pass rate, percentage points',19,title,True)
    text(1224,197,'Local peak (N)',19,title,True,'mm')
    text(422,228,'old  →  new',17,muted)
    text(1224,228,'95th percentile, old  →  new',17,muted,False,'mm')
    center=885
    for tick in (-12,-8,-4,0,4,8,12):
        x=center+tick*16
        text(x,231,str(tick).replace('-','−'),16,muted,False,'mm')
    blocks=[
        ('door','SLIDING FLOOR    /    246 sequences, 41 models','complete',
            [('open135','Opening     90 → 135 ms','floor'),('open180','Opening     90 → 180 ms','floor')]),
        ('additional','RAISED V DRUM    /    534 additional starts, 89 thin models','full',
            [('jaw110','Jaws           75 → 110 ms','jaw'),('stair17','Stairs         18 → 17 Hz','stair')]),
        ('varied','EARLIER DRUM INSERTS    /    324 starts, 36 varied models','full',
            [('stair17','Stairs         18 → 17 Hz','stair'),('stair16','Stairs         18 → 16 Hz','stair')])]
    for j,(tag,heading,metric,arms)in enumerate(blocks):
        y=270+175*j
        line(48,y-16,1392,y-16)
        text(48,y+6,heading,17,teal,True)
        for tick in (-12,-8,-4,0,4,8,12):
            x=center+tick*16
            line(x,y+27,x,y+136,muted if tick==0 else grid,2 if not tick else 1)
        for i,(name,label,part)in enumerate(arms):
            pos=y+55+i*54
            info=find(changes,panel=tag,test=name,metric=metric)
            counts=[];peaks=[]
            for arm in (info['control'],name):
                src=door if tag=='door'else drum
                v=find(src,panel=tag,arm=arm,subset='all')
                counts.append(v[metric])
                peak=find(opened,panel=tag,arm=arm)['obs_floor_peak_N_p95'] if tag=='door'else v[part+'_peak_N_p95']
                peaks.append(float(peak))
            text(48,pos,label,22)
            text(422,pos,' → '.join(counts),22,title,True)
            low,mid,high=[float(info[k])for k in ['lower95','change_pp','upper95']]
            assert low>=-12 and high<=12,(low,high)
            text(625,pos,f'{mid:+.1f}'.replace('-','−'),19,muted,False,'rm')
            line(center+low*16,pos,center+high*16,pos,title,3)
            point(center+mid*16,pos,title)
            text(1224,pos,' → '.join(f'{v:.3f}' for v in peaks),22,teal if peaks[1]<peaks[0]else gold,True,'mm')
    line(48,785,1392,785)
    text(48,817,'Dots show the paired change. Lines show 95% intervals from 20,000 resamples of whole models.',20,title)
    text(48,851,'Floor passes require a complete sequence. Drum passes require one exit and every mechanical check.',19,muted)
    text(48,881,'Peak force covers first approved openings for the floor and all starts for the jaws and stairs. Damage remains unmeasured.',19,muted)
    return img.resize((1440,915),Image.Resampling.LANCZOS)
if __name__=='__main__':
    with (root/'comparison_270101_1553.png').open('xb') as target:draw().save(target,format='PNG')


"""Summarize the 2 × 2 tooth split by starting pile and integration step."""
from expanded_261231_1453 import rows, sets, ensure, tally_group, paired, stamp, records, save
from section_261231_1503 import FOUR, QUARTER, DRUM, BOTTLE, MATCHED, RUN, prepare, shape, ROOT
import numpy as np

NAMES=['Original throughout','Bottle end reversed','Drum end reversed','Reversed throughout']

def compare():
    coarse={QUARTER:sets(rows('common'))[QUARTER],FOUR[-1]:sets(rows('combined'))[FOUR[-1]]}
    coarse.update(sets(ensure('sections',[BOTTLE,DRUM],MATCHED,12.5,8)))
    fine=sets(ensure('refined',FOUR,MATCHED,5,8))
    results=[]
    for arm,label in zip(FOUR,NAMES):
        delta=paired(coarse[arm],fine[arm],'passed')
        for us,source in [(12.5,coarse),(5,fine)]:
            g=source[arm]
            assert len(g)==24 and all(t['us']==us and t['stop']==t['stall'] for t in g)
            t=tally_group(g)
            d=paired(source[QUARTER],g,'passed')
            results.append(dict(arm=label,design=arm,step_us=us,**t,gained_vs_normal=d['up'],lost_vs_normal=d['down'],
                                changed_with_step=delta['up']+delta['down']))
    return results

def interruptions():
    out=[]
    for tag in ('common','combined','sections','refined'):
        for r in records(tag):
            if r['design'] not in FOUR or r['status']!='stall':continue
            out.append(dict(batch=tag,arm=NAMES[FOUR.index(r['design'])],**{k:r[k] for k in
                'us pill seed signature turn seat lead pitch overlip yaw closure_s end_s pinch_ms feed_ms'.split()},
                after_closure_ms=round(1000*(float(r['end_s'])-float(r['closure_s'])),2)))
    return out

class Cutaway:
    def __init__(self,report):
        from PIL import Image, ImageDraw, ImageFont
        self.image=Image.new('RGB',(3000,1890),'#F7FAF9')
        self.pen=ImageDraw.Draw(self.image)
        self.data=report
        self.ink='#0A2F40'
        self.muted='#45616F'
        self.teal='#007970'
        self.orange='#C34A1B'
        self.line='#CEDDDC'
        self.fonts={}
    def text(self,x,y,body,size,fill=None,bold=False,anchor='lm'):
        from PIL import ImageFont
        from pathlib import Path
        if (size,bold) not in self.fonts:
            name=Path('/System/Library/Fonts/Supplemental')/('Arial Bold.ttf' if bold else 'Arial.ttf')
            if not name.exists():
                name=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
            self.fonts[size,bold]=ImageFont.truetype(str(name),2*size)
        f=self.fonts[size,bold]
        box=self.pen.textbbox((2*x,2*y),body,font=f,anchor=anchor)
        assert 0<=box[0]<box[2]<=3000 and 0<=box[1]<box[3]<=1890,body
        self.pen.text((2*x,2*y),body,font=f,fill=fill or self.ink,anchor=anchor)
    def stroke(self,x,y,x2,y2,c=None,w=1):
        self.pen.line((2*x,2*y,2*x2,2*y2),fill=c or self.line,width=w*2)
    def rail(self,arm,y):
        cuts=[np.asarray(o['vertices']) for o in shape(arm,'H24') if o['move']==1]
        assert len(cuts)==8
        last=None
        for v in cuts:
            a=v[np.isclose(v[:,0],-1.4)&(v[:,2]>5)][:,1:]
            assert a.shape==(2,2)
            (x1,y1),(x2,y2)=[(390+10*(u+70.15),y-10*(z-24.45)) for u,z in a]
            rev=y2<y1
            color=self.orange if rev else self.teal
            if last:self.stroke(*last,x1,y1,self.ink,2)
            self.stroke(x1,y1,x2,y2,color,5)
            last=(x2,y2)
    def render(self,file):
        prepare()
        self.pen.rectangle((0,0,3000,348),fill=self.ink)
        self.text(42,37,'SIMULATION     /     24 MATCHED CAPSULE PILES     /     8 TEETH PER ROW',18,'#75E6D2',True)
        self.text(40,90,'Which way should the teeth face?',50,'white',True)
        self.text(42,143,'Both rails alternate at 18 Hz. The right rail is offset by 1.42 mm. The wing height is fixed at 45 mm.',24,'#D6E8EE')
        self.text(42,218,'Tooth pattern',24,self.ink,True)
        self.text(390,218,'Bottle',21,self.muted,True)
        self.stroke(475,218,764,218,self.muted,2)
        self.pen.polygon([(1528,436),(1508,426),(1508,446)],fill=self.muted)
        self.text(845,218,'Drum',21,self.muted,True,'rm')
        for x,lbl in [(1030,'12.5 µs step'),(1310,'5 µs step')]:
            self.text(x,205,lbl,23,self.ink,True,'mm')
            for dx,h in [(-59,'Clean'),(59,'Stall')]:
                self.text(x+dx,238,h,19,self.muted,True,'mm')
        self.stroke(41,265,1458,265)
        for i,(arm,name) in enumerate(zip(FOUR,NAMES)):
            y=328+123*i
            self.text(42,y,name,26,self.ink,True)
            self.rail(arm,y)
            for j,x in enumerate([1030,1310]):
                record=self.data[2*i+j]
                assert record['design']==arm and record['step_us']==[12.5,5][j]
                self.text(x-59,y,str(record['passed']),37,self.ink,True,'mm')
                self.text(x+59,y,str(record['stop']),33,self.muted,False,'mm')
            self.stroke(41,y+60,1458,y+60)
        self.stroke(41,799,84,799,self.teal,5)
        self.text(99,799,'Original slope',21,self.teal,True)
        self.stroke(321,799,364,799,self.orange,5)
        self.text(379,799,'Reversed slope',21,self.orange,True)
        self.text(665,799,'Side view of the left rail at rest. Both rails change together.',21,self.muted)
        self.text(41,858,'Each number counts runs out of 24. Clean means eight single drops with no stall, pending exit, or force warning.',22,self.ink)
        self.text(41,901,'The two step sizes repeat the same piles. They test sensitivity to the simulation clock. Physical testing is still needed.',22,self.muted)
        with file.open('xb') as stream:self.image.resize((1500,945),1).save(stream,'PNG')

if __name__=='__main__':
    report=compare()
    when=stamp()
    stalls=interruptions()
    assert sum(r['stop'] for r in report)==len(stalls)
    save('reversal_totals',report,when)
    save('reversal_stalls',stalls,when)
    Cutaway(report).render(ROOT/'analysis'/f'reversal_{when}.png')

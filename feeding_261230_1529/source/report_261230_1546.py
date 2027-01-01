"""Generate a reader-facing brief from the audited run tables."""
from pathlib import Path
from analyze_261230_1544 import *
from datetime import datetime
from inlet_view_261230_1554 import Cutaway
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor,Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
for style,mac,linux in [('A','Arial','DejaVuSans'),('B','Arial Bold','DejaVuSans-Bold')]:
    path=Path('/System/Library/Fonts/Supplemental')/(mac+'.ttf')
    if not path.exists():path=Path('/usr/share/fonts/truetype/dejavu')/(linux+'.ttf')
    pdfmetrics.registerFont(TTFont(style,str(path)))
navy='#102F40';ink='#24475A';teal='#006A63';light='#E1F3F0';slate='#4E6877';white='#FFFFFF';rust='#A13B17';fawn='#FCEDE5';pale='#EFF4F6'
def pct(n,d):return f'{100*n/d:.1f}%'
def one(rows,**kw):
    x,=select(rows,**kw);return x
class Paper:
    def __init__(self,q):
        self.q=q;self.pg=0
        self.dest=ROOT/datetime.now().strftime('feeding_results_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.c=Canvas(str(self.dest),pagesize=(612,792))
        self.c.setAuthor('Open vitamin dispenser study');self.c.setTitle('Where capsules stop and how to lift them')
    def rect(self,x,y,w,h,c):
        self.c.setFillColor(HexColor(c) if isinstance(c,str) else c)
        self.c.rect(x,792-y-h,w,h,fill=1,stroke=0)
    def txt(self,x,y,s,sz=10,f='A',c=ink,align='l',lim=536):
        s=str(s); width=pdfmetrics.stringWidth(s,f,sz)
        assert width<=lim+.1,(s,width,lim)
        self.c.setFont(f,sz);self.c.setFillColor(HexColor(c))
        {'l':self.c.drawString,'r':self.c.drawRightString,'c':self.c.drawCentredString}[align](x,792-y,s)
    def para(self,y,s,end,sz=10.8,c=ink,x=38,w=536):
        for i,line in enumerate(simpleSplit(s,'A',sz,w)):
            baseline=y+1.33*sz*i
            assert baseline<=end,(s,baseline,end)
            self.txt(x,baseline,line,sz,'A',c,lim=w)
    def head(self,y,s):self.txt(38,y,s,14,'B',navy)
    def start(self,theme,title,sub):
        if self.pg:self.c.showPage()
        self.pg+=1
        self.rect(0,0,612,6,teal)
        self.txt(38,33,'OPEN DISPENSER    /    '+theme.upper(),9,'B',teal)
        self.txt(574,33,'SIMULATION    •    30 DEC 2026',9,'B',slate,'r')
        self.txt(38,70,title,23,'B',navy)
        self.para(96,sub,132,11.5)
        self.rect(38,752,536,1,'#C9DDE4')
        self.txt(38,770,'Rigid capsules    /    Numerical experiments only    /    No hardware or shell damage testing',9,'A',slate)
        self.txt(574,770,f'{self.pg:02d}   /   07',9,'B',teal,'r')
    def info(self,y,h,title,body,alert=False):
        color=rust if alert else teal
        self.rect(38,y,536,h,fawn if alert else light);self.rect(38,y,3,h,color)
        self.txt(52,y+20,title,11.5,'B',color,lim=504)
        self.para(y+39,body,y+h-9,10.5,navy,52,506)
    def table(self,y,width,header,rows,height=23,highlight=()):
        assert sum(width)==536
        for i,row in enumerate([header]+rows):
            x=38
            assert len(row)==len(width)
            self.rect(x,y,536,height,navy if not i else light if i-1 in highlight else pale if i%2 else white)
            for j,(w,v) in enumerate(zip(width,row)):
                self.txt(x+7 if not j else x+w-7,y+height*.5+3.5,v,9.5 if not i else 10,
                 'B' if not i or not j or i-1 in highlight else 'A',white if not i else teal if i-1 in highlight else navy,
                 'l' if not j else 'r',w-12)
                x+=w
            y+=height
    def picture(self,rel,top,h):
        self.c.drawImage(str(ROOT/rel),30,792-top-h,width=552,height=h,preserveAspectRatio=True,mask='auto')
    def opening(self):
        q=self.q
        self.start('Feed geometry','Can a close-fitting V line up the capsule?',
         'The +1.5 mm flush V with a separate shaker led the five-command width test. It helped feeding, while the first capsule often arrived at an angle. Test the larger size at the drum entrance first.')
        self.picture('validation/vee_mouth_261230_1545.png',133,308)
        self.head(462,'One capsule, open drum, no shaker')
        self.para(481,'For each profile I released 12 capsule shapes from five poses. The four staggered steps ran in opposite phases at 17 cycles per second. An approach counted as straight if the capsule was within 10° in plan when its center reached a plane 12 mm upstream of the lip.',529,10.2)
        rows=[]
        for k,t in [('vfastwide','Uncapped 90° V'),('vfast3','Flush rim, +0.3 mm'),('vfast8','Flush rim, +0.8 mm'),('vfast15','Flush rim, +1.5 mm'),('vfastwall8','Raised sides, +0.8 mm')]:
            a=q.solo('vtrial',k);b=q.solo('vextra',k)
            rows.append([t,a['toe'],a['toe10'],a['seated'],b['seated']])
        self.table(533,[162,83,86,91,114],['Total extra width','Reached','Straight','Seated / 60','New poses / 48'],rows,21,(2,))
        self.para(678,'Reached, straight, and seated count all 60 releases. The last column counts end seating on four other poses per shape using half the time step. Both pose and resolution changed. Seated means fully inside the open pocket after three seconds of drive. No dose was released.',726,10.2,slate)
    def loaded(self):
        q=self.q
        self.start('Loaded V test','The load changes what works',
           'The same 24 bottle configurations faced each design for three commands. The main comparison kept low rebound, low sliding friction, the same shaker, and the same motor timing.')
        self.head(144,'Three consecutive clean releases')
        rows=[]
        for suffix,t in [('wide','Uncapped 90° V'),('3','Flush +0.3 mm'),('8','Flush +0.8 mm'),('15','Flush +1.5 mm'),('wall3','Sides +0.3 mm'),('wall8','Sides +0.8 mm'),('wall15','Sides +1.5 mm'),('lock','Fixed, sides +0.8')]:
            a,b=[q.get('vbulk',n+suffix) for n in ['vfast','vslow']]
            rows.append([t,a['passed'],a['feed'],a['stop'],b['passed'],b['feed'],b['stop']])
        self.rect(38,160,143,20,pale);self.rect(181,160,197,20,fawn);self.rect(378,160,196,20,light)
        self.txt(279,174,'FAST FAMILY',9,'B',rust,'c');self.txt(476,174,'SLOW FAMILY',9,'B',teal,'c')
        self.table(180,[143,58,79,60,58,78,60],['Piles out of 24','Clean','Squeeze','Stop','Clean','Squeeze','Stop'],rows,20,(2,))
        self.para(377,'Fast uses a 5 mm rise, 2.7 mm radius, four staggered pitches, and 17 Hz. Slow uses an 11 mm rise, 1.6 mm radius, five aligned pitches, and 6 Hz. The families differ in multiple ways. Fixed retains the respective staircase with the orbit turned off. All retain background vibration.',424,10.2,slate)
        self.head(454,'Five commands on a separate set of 24 piles')
        rows=[]
        for k,t in [('reference','Original downhill'),('vslowwide','Slow, uncapped V'),('vslow3','Slow, flush +0.3'),('vslow8','Slow, flush +0.8'),('vslow15','Slow, flush +1.5'),('vslowwall8','Slow, sides +0.8'),('vslowlock','Fixed, sides +0.8'),('vfast8','Fast, flush +0.8')]:
            r=one(q.nums,batch='confirm',design='reference') if k=='reference' else q.get('vcheck',k)
            rows.append([t,r['passed'],r['first_aligned'],r['repeat'],r['feed'],r['stop']])
        self.table(470,[147,66,90,89,83,61],['Piles out of 24','Clean','Straight*','Empty twice','Squeeze','Stop'],rows,21,(3,))
        self.para(677,'* First nose to reach the lip within 10° from above, counted once per pile. This is a later station than page 1. Squeeze counts sustained opposing loads involving a moving feeder. Stop includes a motor stall or timeout. The five-command panel uses a 12.5 microsecond step, versus 25 above.',734,10.3,slate)
    def widths(self):
        q=self.q
        self.start('Width follow-up','Does extra clearance help under load?',
          'The +1.5 mm mouth led on the first 24 piles. I tested all three flush widths on the other 48, retaining the 2.8 mm bottom slot, the background shaker, and the slower orbit. The fixed version has identical +1.5 mm surfaces.')
        self.head(154,'Five clean commands and early alignment')
        names=[('reference','Original downhill'),('vslow3','Flush +0.3 mm'),('vslow8','Flush +0.8 mm'),('vslow15','Flush +1.5 mm'),('fixed_flush15','Fixed +1.5 mm')]
        rows=[]
        for k,t in names:
            a=one(q.width,design=k)
            if k in WIDTHS:n=q.get('vcheck',k)['passed']
            elif k=='reference':n=one(q.nums,batch='confirm',design=k)['passed']
            else:n=sum(s['passed'] for s in readout('bottle') if s['batch']=='fixed' and s['design']==k and s['seed']<155203)
            rows.append([t,n,a['passed']-n,a['passed'],a['first_aligned'],a['feed'],a['stop']])
        self.table(173,[132,60,66,70,74,76,58],['Piles','First 24','Next 48','All 72','Straight','Squeeze','Stop'],rows,23,(3,4))
        self.para(334,'First, next, and all count piles with one clean release on each of five commands. Straight, squeeze, and stop are counts out of 72. Straight measures the first nose to reach the lip. A clean delivery can follow a crooked approach.',381,10.5,slate)
        self.head(405,'Does a size-specific width stand out?')
        rows=[]
        for k,t in names:
            a,b=[one(q.sizes,design=k,drum=d) for d in ['H22','H24']]
            c=one(q.width,design=k)
            rows.append([t,a['passed'],b['passed'],c['repeat'],c['pinch'],c['over025']])
        self.table(421,[133,72,72,87,77,95],['Piles','H22 / 36','H24 / 36','Two empty','Drum flag','Over 0.25*'],rows,22,(3,4))
        self.para(574,'The two size groups use different drums. Diameters are 7.44–7.60 mm and 8.34–8.56 mm, respectively. * Peak numerical overlap above 0.25 mm anywhere in the run is a sensitivity check, not a damage limit.',624,10.1,slate)
        d=one(q.diff,design='vslow15',reference='fixed_flush15',metric='passed')
        self.info(642,90,'What motion added at the same width',
          f"The moving version gained {d['up']} successful sequences and lost {d['down']} against fixed steps. The difference was {d['pp']:+.1f} percentage points. A 95% paired interval ran from {d['low']:+.1f} to {d['high']:+.1f}. It covers variation across six seed groups only.")
    def transfer(self):
        rows=readout('controls')
        get=lambda panel,k:one(rows,panel=panel,design=k)
        ref=get('main','vslow15')
        assert (ref['partial'],ref['partial_throat'],ref['empty'],ref['h24_misses'],ref['seated_exit10'])==(32,31,33,33,310)
        fine=one(self.q.main,batch='finer',design='vslow15')
        assert (fine['press'],fine['pinch'],fine['feed'],get('finer','vslow15')['h24_misses'])==(6,4,2,28)
        self.start('Inlet detail','Where the moving V still fails',
            'At 12.5 µs, all 33 empty turns with the moving +1.5 mm V involved the larger insert. The nose was inside the throat in 32. The throat supplied the largest backward normal impulse in 31.')
        self.head(154,'Same starting pile, same capsule, second closure')
        Cutaway(self).paint(166)
        self.para(349,'Top view of capsule 3, profile BI1, seed 155204. Feed runs left to right. Gray bands mark the throat. The cover, steps, and neighbors are hidden. The right throat wall supplied the largest backward normal impulse of any individual solid on that capsule in all five moving dwells. This selected failure reversed the average advantage of motion.',410,10.3,slate)
        self.head(436,'What if we switch off the separate shaker?')
        body=[]
        for arm,title in [('main','18 Hz shaker, 12.5 µs'),('quiet','Shaker off, 12.5 µs'),('finer','18 Hz shaker, 5 µs')]:
            a,b=[get(arm,k) for k in PAIR]
            body.append([title,a['passed'],b['passed'],b['empty'],b['partial'],b['stalled']])
        self.table(450,[157,73,81,74,77,74],['Test','Fixed / 72','Orbit / 72','Empty','Partway','Stalls'],body,21,(0,))
        self.para(550,'Fixed and orbit count piles with five clean releases. The last three columns cover moving rails only. Partway counts empty turns with the nose at or beyond the lip. Reducing the time step from 12.5 to 5 µs on the same 72 piles changed squeeze warnings from zero to six runs, four at the drum and two at the feeder. At 5 µs, 28 of 33 empty turns involved the larger insert.',613,10.3,slate)
        self.info(634,98,'Measure the inlet separately from the moving V',
         'At the nominal step, all 310 clean moving releases had the exiting capsule seated within 10° of the drum axis before closure. Only 18 of 72 piles had a first nose within 10° in top view at the lip. Film the nose, the capsule angle, and full seating separately. Check the larger geometry first.')
    def diagnose(self):
        self.start('Locating the blockage','A missed feed can be a partial insertion',
           'I replayed 886 archived commands. The original detector tracked the center. In 83 of 314 empty turns the capsule nose was already past the lip at closure. Those turns cannot all be called upstream bridges.')
        self.picture('replay/uphill_261230_1537.png',135,308)
        self.head(461,'Where the leading capsule was at closure')
        rows=[]
        for site,name in [('hopper','Before cover, center upstream of −40 mm'),('entrance','Cover entrance, center −40 to −30 mm'),('covered','Under cover, center beyond −30 mm'),('partial','Nose at or beyond lip, any center position')]:
            g=select(self.q.sites,site=site)
            rows.append([name,sum(r['n'] for r in g),sum(r['repeated'] for r in g),sum(r['quiet'] for r in g)])
        self.table(476,[236,76,98,126],['Position along feed axis','Empty','Repeated*','Travel under 1 mm'],rows,21,(3,))
        self.para(601,'* Same lead capsule within 1 mm along the feed direction at consecutive empty closures. Travel is the range during the 0.56 s dwell. These measures overlap. Multiple turns on one pile are correlated. The lip is at −11.78 or −12.68 mm, depending on drum size.',651,10.1,slate)
        self.info(658,79,'Two distinct locks in the original channel',
          'One capsule turned crosswise and braced against the roof and both banks 24.3 mm upstream. Another extended 7.1 mm into the inlet, caught between the two throat sides and a follower. The next design needs clearance at both locations.')
    def comparison(self):
        q=self.q
        self.start('Matched five-turn trials','Fixed stairs are a useful control',
          'These 72 new piles represent 12 long hard-capsule profiles and six starting arrangements each. A clean run completed all five commands with exactly one exit each, no stop, and no sustained squeeze warning.')
        self.head(148,'Fixed versus orbiting, with the same background shaker')
        names=[('reference','Original downhill'),('steep','35° downhill'),('compact','35° and short cover'),('locked','Fixed stairs, 4.4 mm'),('bare','Smooth orbit, 4.4 mm')]+[(f'mm{g}',f'Orbit, {g/10:.1f} mm slot') for g in (12,28,44,60,72)]
        rows=[]
        for name,title in names:
            r=q.get('confirm',name)
            rows.append([title,r['passed'],r['repeat'],r['stop'],r['pinch'],r['feed'],r['first_aligned']])
        self.table(162,[152,55,74,51,61,71,72],['Piles out of 72','Clean','2 empty','Stop','Drum*','Feeder*','Straight'],rows,21,(3,6))
        self.para(414,'* Opposing-load warnings on the indicated mechanism. Two empty means at least one pair of consecutive empty completions. Stops end a run early. Events overlap. Straight uses the first nose as on page 2. The inclined track uses an 11 mm rise. Changing its center gap also changes the local support height.',460,10,slate)
        self.head(483,'How much does the numerical setup matter?')
        rows=[]
        for name,title in [('reference','Original'),('compact','Short cover'),('locked','Fixed 4.4'),('mm28','Orbit 2.8'),('mm60','Orbit 6.0')]:
            v=select(q.nums,design=name)
            rows.append([title]+[one(v,batch=k,us=u)['passed'] for k,u in [('refine',25),('confirm',12.5),('refine',5),('unique',12.5),('face',12.5)]])
        self.table(497,[120,72,74,63,99,108],['Clean out of 24','25 µs','12.5 µs','5 µs','Seams joined','Softer surface'],rows,20,(2,3))
        self.para(637,'Each row reuses 24 piles. The last two columns use 12.5 microseconds and change one condition at a time. The seam test discards coincident contact points with matching normals on the same body. The softer surface changes friction from 0.23 to 0.25 and normal stiffness from 8,000 to 4,000 N/m. Both use 0.40 normal restitution.',696,10.1,slate)
        self.para(711,'The fixed and moving 4.4 mm rows isolate rotation. The 2.8 mm and 6.0 mm rows change geometry too. Avoid selecting a winner from small differences.',740,10.5)
    def close(self):
        q=self.q
        self.start('Empirical validation plan','What the fingers actually carry',
           'The fast orbit lifted individual capsules, sometimes by throwing them into the air. The average behavior of a pile can hide that motion. This is one selected example with the drum held open.')
        self.picture('replay/orbital_lift_261230_1542.png',134,247)
        self.head(407,'Can the drive work without help from the pile?')
        self.para(428,'With the 2.8 mm slot and 5 mm rise, the fast staggered steps seated 39 of 60 isolated capsules. Locking the same steps gave zero. A smooth moving surface seated one. Raising the climb to 11 mm cut seating to five. These comparisons used no shaker.',486,10.7)
        self.info(492,80,'Measure the printed channel first',
          'Use the same inert blank in each lane of one size. Measure both ends and the widest part of the blank. Record whether it centers, rubs, or rocks. Slowly tilt the strip from both ends and record the first motion and whether the capsule exits.')
        self.head(603,'Then test motion, one variable at a time')
        self.para(625,'Compare fixed and moving halves at equal gap and surface finish. Film top and side with a scale, starting with one instrumented lane and no shaker. Track angle at the approach, rise, and full seating. Then vary background vibration and test matched fills. Count all commands, including misses, stalls, multiple exits, and visible shell defects.',690,10.5)
        self.para(699,'The model prescribes finger motion. It cannot predict actuator deflection or damage. A 0.5 N opposing load for 10 ms is a warning threshold only. No hardware validation has been performed.',740,10.4,rust)
    def render(self):
        self.opening();self.loaded();self.widths();self.transfer();self.diagnose();self.comparison();self.close()
        self.c.save();print(self.dest)
def readout(prefix):
    path=sorted((ROOT/'analysis').glob(prefix+'_2*.csv'))[-1]
    def parse(x):
        try:return int(x)
        except ValueError:
            try:return float(x)
            except ValueError:return x
    with path.open() as f:return [{k:parse(x) for k,x in r.items()} for r in csv.DictReader(f)]
class Tables:
    def __init__(self):
        self.width=readout('width_test');self.sizes=readout('width_sizes');self.diff=readout('paired');self.main=readout('performance');self.one=readout('isolated')
        self.nums=readout('numerics');self.sites=readout('sites')
    def get(self,t,n):return one(self.main,batch=t,case='low23',design=n)
    def solo(self,t,n):return one(self.one,batch=t,design=n)
if __name__=='__main__':Paper(Tables()).render()

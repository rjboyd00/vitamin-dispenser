"""Generate a reader-facing brief from the audited run tables."""
from pathlib import Path
from analyze_261231_0030 import *
from score_261230_1442 import select
from datetime import datetime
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
        self.dest=ROOT/datetime.now().strftime('inlet_report_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.c=Canvas(str(self.dest),pagesize=(612,792))
        self.c.setAuthor('Open vitamin dispenser study');self.c.setTitle('The last step into the drum')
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
        self.txt(574,33,'SIMULATION    •    31 DEC 2026',9,'B',slate,'r')
        self.txt(38,70,title,23,'B',navy)
        self.para(96,sub,132,11.5)
        self.rect(38,752,536,1,'#C9DDE4')
        self.txt(38,770,'Rigid capsules    /    Numerical experiments only    /    No hardware or shell damage testing',9,'A',slate)
        self.txt(574,770,f'{self.pg:02d}   /   05',9,'B',teal,'r')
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
    def first(self):
        q=self.q
        self.start('Design decision','Can the staircase feed without a shaker?',
            'Yes, in some simulated fills. The revised inlet reduced partial entries at the same rail speed. Most remaining empty turns involved capsules still upstream. The larger capsules still need work.')
        self.head(157,'What changed on the same 48 new bottle fills')
        seq=[('Original, slow',STANDARD,OFF),('Revised, slow',LOW,OFF),('Original, fast',RAPID,OFF),('Revised, fast',PRIMARY,OFF),
             ('Original, slow + shaker',STANDARD,SHAKE),('Revised, fast + shaker',PRIMARY,SHAKE)]
        out=[]
        for title,n,law in seq:
            r=q.get(n,law)
            out.append([title,r['passed'],r['any_partial'],r['any_up'],r['stop'],r['press']])
        self.table(174,[157,73,70,84,63,89],['Inlet and motion','Clean','Partial','Upstream','Stall','Squeeze'],out,23,(3,4))
        self.para(357,'Each column counts fills, out of 48. Clean means five commands with exactly one exit each, no motor stop, and no sustained squeeze warning. Partial and upstream indicate at least one empty turn with the capsule nose at or beyond the lip, or still short of it. Failures may overlap. A stop ends a run early.',414,10.5,slate)
        self.head(438,'Holding the fast drive constant, with the shaker off')
        rows=[]
        for title,n,b in [('Original',RAPID,'confirm'),('Lower cover only',CAP,'parts'),('Raised rails and ramp',RAMP,'parts'),('Both changes',PRIMARY,'confirm')]:
            r=q.get(n,batch=b)
            rows.append([title,r['turns'],r['miss'],r['partial'],r['deep'],r['upstream'],r['passed']])
        self.table(455,[126,67,55,67,69,79,73],['Geometry','Turns','Empty','Partial','≥1 mm','Upstream','Clean fills'],rows,22,(3,))
        self.para(583,'Here the middle columns count turns. The ≥1 mm column excludes noses that barely reached the lip. The two component checks were added after the initial comparison. Each reuses the same 48 fills. All rows here use a 12.5 microsecond integration step.',629,10.1,slate)
        self.info(645,91,'How much did the inlet help?',
         'With fast rails, 14 fills switched from failing to clean and five went the other way. The revision left two substantial partial entries across 240 turns, plus one grazing the lip. Eight fills still triggered a squeeze warning. Keep the no-shaker version as a prototype candidate.')
    def sketch(self,x,y,n,title):
        obj=shape(n,'H24')
        c=self.c
        self.rect(x,y,261,210,pale)
        self.txt(x+10,y+18,title,11,'B',navy)
        def pixel(a,b):return x+10+3.72*(a+51),792-(y+36+3.72*(51-b))
        def line(a,b,col,w=2):
            c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.line(*pixel(*a),*pixel(*b))
        for t in obj:
            i=t['id'];v=t['vertices']
            if i in (65,66,67):
                lo=sorted(set((a[1],a[2]) for a in v if a[2]<80))
                line(*lo,slate,3)
            if i==62:
                a=np.asarray(v)
                pts=sorted(set((a[1],a[2]) for a in v if a[2]>23.1))
                line(*pts,teal,4)
            if t['move']==1:
                lo,hi=v[1][1:],v[3][1:]
                if hi[0] < -51:continue
                if lo[0]<-51:
                    lo=(-51,lo[1]+(-51-lo[0])*(hi[1]-lo[1])/(hi[0]-lo[0]))
                line(lo,hi,'#316ABA')
                if hi[0]<-25:line(hi,(hi[0],hi[1]+2.7),'#316ABA')
        for sign in [-1,1]:
            line((sign*12.375,12.95),(sign*12.375,22),navy,2)
        line((-12.375,12.95),(12.375,12.95),navy,3)
        line((-12.675,24),(-12.675,45),'#95B2BC',.75)
        self.txt(x+14,y+45,'Cover',9,'B',slate)
        self.txt(x+13,y+185,'Last treads',9,'B','#316ABA')
        self.txt(x+112,y+110,'Ramp',9,'B',teal)
        self.txt(x+201,y+157,'Pocket',9,'B',navy)
    def geometry(self):
        self.start('Transfer geometry','The last 9 mm before the drum',
          'The candidate raises the two stair rails and their outer supports, steepens the fixed ramp, and lowers the last section of the cover. The drum cavity, throat width, and V cross-section stay the same.')
        self.sketch(38,148,STANDARD,'Original transition')
        self.sketch(313,148,PRIMARY,'Revised transition')
        self.para(375,'Side sections of the large insert in millimeters, with the rails at their mean positions. Only the last treads are shown. The vertical gray line is the inlet plane. The pocket is shown open.',408,10,slate)
        self.table(424,[246,138,152],['Dimension or setting','Original, slow','Revised, fast'],[
            ['Rail and support elevation change','0 mm','+1.50 mm'],
            ['Ramp fall over 9 mm','1.98 mm (12.4°)','3.20 mm (19.6°)'],
            ['Overhead change at lip','0 mm','−5.50 mm'],
            ['Center gap beneath cover at lip, H22','22.17 mm','16.67 mm'],
            ['Center gap beneath cover at lip, H24','23.23 mm','17.73 mm'],
            ['Circular motion, radius and frequency','1.6 mm at 6 Hz','2.4 mm at 12 Hz'],
            ['Peak rail acceleration from the orbit','0.23 × gravity','1.39 × gravity']],21,(1,5))
        self.para(612,'The cover change starts 30 mm upstream of the shaft center, ramps down to the fixed approach, and stays constant over its last 9 mm. Both halves orbit continuously, half a cycle apart. Each row has five teeth. The separate shaker, when enabled, applies a global 18 Hz input peaking at 1.9 times gravity.',662,10.3,slate)
        self.info(670,71,'Keep the mechanical distinction clear',
          'The shaker-free option still moves the feed rails rapidly. The model prescribes their path regardless of resistance. Actual torque, deflection, shaft loads, and vibration transmitted into the bottle are unknown.')
    def evidence(self):
        self.start('Failure diagnosis','A nose past the lip can be misleading',
          'In this matched example, one capsule rested 5.10 mm into the inlet. Only the fixed ramp and its banks touched it during loading. The throat walls did not cause this particular blockage.')
        self.picture('replay/inlet_comparison_261231_0028.png',132,329)
        self.para(477,'Selected development example, BB1, seed 155204. The new setup seated the same capsule. It released only two capsules in five commands, with three empty turns upstream. The views show the first closure.',511,10.2,slate)
        self.head(537,'Where the revised design missed on fresh piles')
        self.para(558,'Of 240 commands without the shaker, 48 completed empty across 14 fills. We tracked the leading nose among capsules with centers below the bottle outlet. At least one whole capsule was below that outlet at all 48 closures. Counting the entire bottle would have picked a different leader in 30 cases.',619,10.8)
        self.table(614,[263,88,89,96],['Nose position at closure','H22','H24','Total'],[
          ['More than 20 mm short of inlet',4,34,38],['Within 20 mm, still upstream',3,4,7],['Reached or crossed the inlet plane',1,2,3]],19,(0,))
        self.para(707,'In 35 of the 38 far-upstream misses the front capsule traveled through a range of at least 1 mm along the feed axis during the dwell. Two partial misses had less than 0.25 mm of motion and substantial throat contact. The third barely touched the inlet plane.',740,10.0,slate)
    def verify(self):
        q=self.q
        self.start('Sensitivity and bench test','Keep the shaker removable for now',
          'The revised transfer reduced partial insertions at both time steps. The ranking for five clean commands flipped against the original shaker-assisted setup. These trials do not establish equal reliability.')
        self.head(152,'Same 48 starting piles, repeated under different assumptions')
        rows=[]
        for batch,title in [('confirm','Nominal'),('refine','Finer step'),('surface','Softer surfaces')]:
            for lab,n,law in [('Shaken original',STANDARD,SHAKE),('Fast original',RAPID,OFF),('Fast revised',PRIMARY,OFF)]:
                if batch=='surface':
                    if law==SHAKE:continue
                    law='all_smooth_quiet'
                d=q.get(n,law,batch)
                rows.append([title,lab,d['passed'],d['strict'],d['partial'],d['press'],d['stop']])
        self.table(167,[94,118,60,67,63,78,56],['Test','Setup','Clean','Strict','Partial','Squeeze','Stop'],rows,20,(2,5,7))
        self.para(366,'Partial counts empty turns. Other columns count fills. Strict also requires the seated and exiting capsule to match, and no numerical contact overlap above 0.25 mm, including settling. This is a sensitivity filter. No damage limit is known.',408,10.3,slate)
        self.para(425,'The finer step is 5 µs instead of 12.5 µs. At the nominal step the softer surface test changes effective stiffness from 8,000 to 4,000 N/m and sliding friction from 0.23 to 0.25. Both use an assumed normal rebound speed ratio of 0.40 and rolling coefficient of 0.008.',470,10.3,slate)
        self.head(493,'Test the larger insert first with inert blanks')
        self.para(514,'At nominal settings the unshaken revision completed five clean turns on 19 of 24 smaller fills and 9 of 24 larger fills. The larger group was responsible for 40 of the 48 empty turns. These two groups use different inserts and capsule profiles.',566,10.6)
        self.para(575,'Compare the two inlets with identical measured rail motion, surface finish, fill count, and dwell. Film the last 55 mm from the side and above. Use a scale to measure nose position at closure, record the actual outlet count, and inspect the blanks for marks. Keep any stopped fills in the record.',633,10.6)
        self.info(646,92,'What would change the decision?',
          'Keep a shaker option until the upstream shortfall, squeeze warnings, and sensitivity to print tolerances have been checked on a guarded rig. The solver flags opposing loads of 0.5 N lasting 10 ms. That threshold is a modeling assumption. It cannot establish physical damage or safe dispensing.',True)
    def limits(self):
        self.start('Model checks','How much can the simulation tell us?',
         'Several numerical choices changed which fills passed. The strongest result is fewer partial insertions at the same fast drive. The exact success rate, squeeze frequency, and motor loads remain unverified.')
        self.head(150,'Same feed path, three representations')
        rows=[['As modeled',28,0,3,8,0]]
        with next((ROOT/'results').glob('confirm_*.csv')).open() as f:
            ref={r['signature']:r for r in collapse(list(csv.DictReader(f))) if r['case']==OFF and r['design']==PRIMARY}
        for k,label in [('point_order','Vertices reversed'),('trimmed','Outer banks trimmed')]:
            with sorted((ROOT/'check').glob(k+'_*.csv'))[-1].open() as f:
                a=collapse(list(csv.DictReader(f)))
            g=stats(a)[0]
            assert g['starts']==48 and len(ref)==48
            switches=sum(ref[t['signature']]['passed']!=t['passed'] for t in a)
            rows.append([label,g['passed'],switches,g['partial'],g['press'],g['stop']])
        self.table(167,[155,77,84,65,89,66],['Revised, fast','Clean','Switched','Partial','Squeeze','Stall'],rows,22,(2,))
        self.para(273,'All runs used the nominal 12.5 µs step without a shaker. Switched counts fills that changed pass status versus the first row. Partial counts empty turns. Other columns count fills. Vertex order changes the numerical representation of an identical solid.',321,10.4,slate)
        self.head(342,'Where the geometry check matters')
        self.para(363,'The original model of the revision let the outside corners of the stationary transfer banks intersect the stationary cover. Trimming those corners removed no material exposed to the capsule. The parts meet with zero clearance. The corrected models are for inspection. They omit the drive, drum, and manufacturing tolerances.',428,10.7)
        self.para(442,'The separate moving-part check bounded 322,048 directed comparisons for the screens and controls. The minimum guaranteed rigid separation was 0.20 mm. That does not guarantee clearance after printing or account for actual rail flexure.',490,10.5)
        self.head(514,'What was tested')
        self.para(535,'The main study comprised 2,664 simulated starts, reusing 120 piles, and 9,575 attempted commands. There were no multiple exits. These counts cover long rigid capsules only. There were 12 profiles and four fresh arrangements per profile in the comparison set. No rare-event rate can be inferred from these repeated tests.',599,10.5)
        self.para(610,'The smaller H22 set spans 21.22–21.80 mm in length and 7.44–7.60 mm in diameter. H24 spans 23.06–23.52 mm and 8.34–8.56 mm. Each new starting pile contained 16 of one profile.',653,10.3,slate)
        self.info(664,74,'What to test first',
          'Use the H24 inlet and watch the approach 20–50 mm upstream, where most missed turns originated. Verify that the same blank advances between cycles and check the shell after any squeeze or stop.')
    def run(self):
        self.first();self.geometry();self.evidence();self.verify();self.limits()
        self.c.save()
        print(self.dest)
class Results:
    def __init__(self):
        path=sorted((ROOT/'analysis').glob('overview_*.csv'))[-1]
        with path.open() as f:self.data=list(csv.DictReader(f))
        with sorted((ROOT/'check').glob('deck_*.csv'))[-1].open() as f:diag=list(csv.DictReader(f))
        assert len(diag)==48 and all(int(t['fully_below'])>0 for t in diag)
        assert sum(t['ix']!=t['lead'] for t in diag)==30
        assert sum(float(t['dc'])< -20 and float(t['range_y'])>=1 for t in diag)==35
        for dr,expected in [('H22',(4,3,1)),('H24',(34,4,2))]:
            a=np.array([float(t['dc']) for t in diag if t['drum']==dr])
            assert (sum(a<-20),sum((a>=-20)&(a<0)),sum(a>=0))==expected
        assert self.get(PRIMARY)['passed']=='28' and self.get(PRIMARY)['partial']=='3'
        assert self.get(PRIMARY,batch='refine')['passed']=='32'
    def get(self,n,law=OFF,batch='confirm'):return one(self.data,design=n,case=law,batch=batch)
if __name__=='__main__':Paper(Results()).run()

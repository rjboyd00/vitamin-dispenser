"""Generate a reader-facing brief from the audited run tables."""
from pathlib import Path
from results_261231_0113 import *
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
        self.dest=ROOT/datetime.now().strftime('staircase_report_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.c=Canvas(str(self.dest),pagesize=(612,792))
        self.c.setAuthor('Open vitamin dispenser study');self.c.setTitle('Why large capsules stop upstream')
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
        self.txt(574,770,f'{self.pg:02d}   /   06',9,'B',teal,'r')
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
    def bars(self,y,g):
        self.rect(38,y,536,125,pale)
        for j,(state,title,d) in enumerate([('clear','Full supply',52),('restricted','Restricted supply',20)]):
            x=176+202*j
            self.txt(x,y+18,title+'  /  '+str(d)+' fills',10,'B',navy)
            for i,a in enumerate(FINALISTS):
                r=next(t for t in g if t['design']==a and t['supply']==state)
                n=r['passed'];b=y+31+i*23
                if not j:self.txt(48,b+9,names[a],10,'B')
                self.rect(x,b,133,10,'#D4E0E6')
                self.rect(x,b,n/d*133,10,teal if a in [SYNC,CAND] else '#7394AA')
                self.txt(x+141,b+9,f'{n}/{d}',10,'B',navy)
    def first(self):
        g=totals(rows('verify'))
        self.start('Design decision','Large capsules need different feed rates',
          'A synchronized circular stroke worked best with a full staircase. An inclined stroke moved isolated capsules much farther, but often jammed the drum when the staircase was crowded. No test used a separate shaker.')
        self.head(155,'What reached the stairs determined which drive worked')
        self.para(176,'Each bar counts fills completing five clean turns on the same 72 new starting arrangements. In 52 fills the entire pile passed the bottle outlet. In the other 20, between 4 and 14 capsules stayed above it. All four designs had the same supply split, fill by fill.',214,10.6)
        self.bars(222,totals(rows('verify'),'design supply'))
        self.head(377,'Five commands per fill, same bottle and drum')
        self.table(391,[130,80,74,76,94,82],['Drive','5 singles','5 clean','Strict','Warnings','Stalls'],
            [[names[x['design']]]+[x[k] for k in ['raw5','passed','strict','press','stall']] for x in g],23,[1])
        self.para(526,'Every column counts fills out of 72. Five singles requires one detected exit on each completed turn, all five turns completed. Clean also excludes pending exits and sustained opposing loads. Strict adds a matching seated capsule and no more than 0.25 mm simulated overlap, including initial settling.',576,10.4)
        self.info(587,87,'What I would test first',
          'With inert blanks, compare the 14 Hz circle on a full stair with the 18 Hz inclined stroke on seven capsules. Keep the outlet visible. Neither setting was dependable across loads, and a capsule nose inside the drum did not establish that the capsule was seated.')
        self.para(700,'The two circular drives each produced five singles on 46 fills. The main gain was fewer load warnings. Of 72 matched fills, 19 gained five clean turns and four lost them. A seed-block bootstrap gives a nominal difference of +20.8 percentage points (95% interval +9.7 to +31.9).',742,10.2,slate)
    def second(self):
        self.start('Failure locations','Two restrictions above the first tooth',
          'In 24 earlier large-capsule fills, all 34 distant misses came from eight restricted fills. Contacts and trajectories locate the restriction. The same capsule can miss several turns.')
        self.picture('diagnosis/projection_261231_0112.png',132,355)
        self.head(512,'Why the front capsule stayed behind')
        self.para(534,'Four piles left one capsule below the outlet. In those cases the lower ledges supported 36–69% of the retained weight at the fifth loading window. In four others, 5–7 capsules made it through. Those piles rested higher, around the shoulder and neck junction.',584,10.6)
        self.para(594,'Across the 34 distant misses, leaders traveled a combined 433.7 mm forward and 425.9 mm back in the loading windows. All received a net backward impulse from the teeth. The return stroke accounted for 28.46 of 28.77 millinewton-seconds of net backward impulse. Even aligned leaders could slip back.',646,10.6)
        self.info(650,86,'How certain is the contact location?',
          'Coincident contacts at the shoulder seam sometimes counted twice. Filtering them changed restricted fills from 8 to 10 of 24. Seven stayed restricted, including all four one-capsule cases. The junction matters, but its exact support force is uncertain.',True)
    def third(self):
        self.start('Stair geometry','An inclined orbit can recover a lone capsule',
          'This selected replay starts with identical capsule poses. Both leaders reach the rear wall. One recovers and seats, while the other stays crosswise. Fifteen capsules remain above the stairs in both cases.')
        self.picture('replay/staircase_261231_0109.png',133,304)
        self.head(456,'Settings for the four matched designs')
        self.table(470,[101,53,64,69,71,88,90],['Drive','Teeth','Pitch','Step','Rise','Motion¹','Rail phase'],
          [[names[a],cases[a].teeth,f'{45.425/cases[a].teeth:.3f}',f'{cases[a].relief:.1f}',cases[a].rise,('2.4 × 2.4' if a in (REF,SYNC) else '2.7 × 1.25'),('180°' if a==REF else '0°')] for a in FINALISTS],21)
        self.para(593,'¹ Dimensions in mm. Motion is horizontal × vertical amplitude, half the stroke. The 45.425 mm run has a 2.8 mm center gap and 10.06 mm V mouth. The 14 Hz circle moves both rails together. Both inclined options run at 18 Hz with vertical motion lagging horizontal motion by 25°.',638,10.4)
        self.info(647,89,'A controlled test without a supporting pile',
          'The five-tooth inclined stroke produced 36/36 clean releases from six isolated poses per capsule type. Changing only the rise to 11 mm or only the orbit to an untilted ellipse gave 0/36. With the finer time step, the inclined stroke gave 34/36 and the original circle 0/36.')
    def profiles(self):
        self.start('Geometry screen','Tooth shape helped less than load control',
          'We screened 367 staircase settings, including controls, on isolated releases. Loaded screens used smaller subsets. Changing pitch or moving the crest helped some starts. No tooth shape consistently prevented upstream misses.')
        self.head(151,'Selected inner rail profiles, viewed from the side')
        self.para(170,'Each line uses actual neutral tooth vertices at the inner edge of one V half. The scales match in both directions. Feed is to the right. The shaded strip is only a drawing background.',200,10.2)
        for i,(a,label) in enumerate([(REF,'Standard'),('r_early_5','Early crest'),('r_round_5','Faceted crown'),(FINE,'Inclined 7')]):
            x=38+272*(i%2);y=201+84*(i//2)
            self.rect(x,y,264,78,pale)
            self.txt(x+9,y+15,label,10,'B',navy)
            parts=[o for o in shape(a,'H24') if o['move']==1]
            line=[]
            for o in parts:
                v=np.array(o['vertices'])
                line.extend(v[(v[:,2]>5)&(abs(v[:,0])<1.41),1:])
            c=self.c;c.setLineWidth(1.65);c.setStrokeColor(HexColor(teal))
            path=c.beginPath()
            for j,(dy,dz) in enumerate(line):
                (path.lineTo if j else path.moveTo)(x+20+(dy+70.15)*4.45,792-y-72+(dz-15)*4.45)
            c.drawPath(path)
        self.head(393,'Matched three-turn tests, 12 fills per row')
        keep=[('pitch',REF,'Standard, 2.7 mm'),('pitch','r_step_5_12','Lower, 1.2 mm'),
        ('pitch','r_step_5_42','Higher, 4.2 mm'),('pitch','r_step_4_27','Four teeth, 2.7 mm'),
        ('contour','r_early_5','Early crest, 2.7 mm'),('contour','r_round_5','Faceted, 2.7 mm'),
        ('spacing',CAND,'Inclined 5, 2.7 mm'),('spacing',FINE,'Inclined 7, 2.0 mm'),
        ('spacing','t_7_34','Inclined 7, 3.4 mm')]
        data=[]
        for tag,a,name in keep:
            r,=totals(selected(tag,a))
            data.append([name,f'{45.425/cases[a].teeth:.2f}',r['passed'],r['far'],r['lip'],r['press']])
        self.table(406,[149,71,69,82,76,89],['Profile, relief','Pitch','3 clean','Far misses','At lip','Warnings'],data,21,[4,7])
        self.para(638,'The first six rows share the original drive and the first set of 12 fills. The last three share another 12 fills and the 18 Hz inclined motion. Compare within each group only. Pitch is in mm. Far and at-lip columns count completed empty turns. Warnings and clean results count fills.',690,10.4)
        self.para(699,'Relief is measured relative to the rising baseline. The net rise between consecutive peaks is total rise divided by tooth count. A taller step changes the end height as well as the face that can catch a capsule on the way back.',738,10.1,slate)
    def fourth(self):
        self.start('Interventions','Separate the load from the motion',
          'The follow-up runs reuse the 72 starting layouts. These are exploratory comparisons. Changing how many capsules are on the stairs reversed the ranking of the two motions.')
        self.head(152,'Less inventory, same original outlet')
        g=totals(rows('reduced'))
        self.table(166,[128,71,81,75,92,89],['Drive','Stock','5 singles','5 clean','Far misses','Stalls'],
          [[names[r['design']],z,r['raw5'],r['passed'],r['far'],r['stop']] for a in [SYNC,CAND] for z,r in [('15–16',next(x for x in totals(rows('verify')) if x['design']==a)),('7',next(x for x in g if x['design']==a))]],22,[3])
        self.para(296,'We kept the seven lowest capsule centers and their orientations. All seven passed the neck in every fill. Removing upper capsules changes the collision sequence and load together. This did not simulate hardware that meters a full bottle into groups of seven.',341,10.5)
        self.head(366,'Wider bottle opening, same 14 Hz circular stroke')
        g=totals(selected('verify',SYNC)+rows('outlet'))
        self.table(381,[146,68,72,73,92,85],['Outlet geometry','Clear','5 singles','5 clean','Warnings','Far misses'],
          [[{SYNC:'28 mm, 23.8 mm slot',FLUSH:'28 mm flush',WIDE:'30 mm flush'}[x['design']]]+[x[k] for k in 'supply_clear raw5 passed press far'.split()] for x in g],22,[2])
        self.para(489,'Clear means every capsule passed entirely below the neck by the first closure. The wider neck also changes the shoulder and side seals. It cleared 14 previously restricted fills, while one new fill became restricted. Five clean turns increased by only 3 fills, with a paired 95% interval of −11 to +19 percentage points.',547,10.4)
        self.para(558,'Size check on the original feeder with identical starting centers, axes, and masses. Shortening each capsule by 10% gave 67/72 clear fills. Reducing diameter by 10% gave 66/72. Doing both gave 71/72, versus 52/72 originally. This only tests outlet clearance and includes looser initial packing.',615,10.4)
        self.info(633,102,'Where the inclined drive stalled',
          'Across the two inclined designs, 26 closures had a nose at least 24 mm inside the lip and no capsule seated. All 26 stalled, and the leaders were pitched at least 52° from horizontal. This retrospective pattern suggests checking both ends of the capsule before turning the drum. A nose alone cannot confirm seating.',True)
    def fifth(self):
        self.start('Numerical checks and bench test','How much confidence to place in the result',
          'Treat these simulations as a way to choose a bench experiment. The model prescribes the motion of rigid stairs and uses compliant contacts for rigid capsules. It cannot predict shell damage or prove dispensing reliability.')
        self.head(150,'Clean five-turn fills on the same 24 layouts')
        labels=[REF,SYNC,CAND,FINE,WIDE,CAND+'_seven']
        q={(x['stage'],x['design']):x for x in condition()}
        self.table(164,[183,116,116,121],['Configuration','Nominal','Finer step','Softer surface'],
            [[names.get(a,'Inclined 5 / seven')]+[str(q[k,a]['passed'])+' / '+str(q[k,a]['strict']) for k in ['verify','refine','friction']] for a in labels],21,[1,4])
        self.para(334,'Each pair is clean / strict, out of 24. The first four rows use the stock opening. The last two rows are exploratory. Nominal uses a 12.5 microsecond time step. Finer uses 5 microseconds. Softer uses 12.5 microseconds and changes both friction and stiffness. The ranking varies with these choices.',385,10.4)
        self.head(404,'What the solver measured')
        self.para(426,'Six large rigid capsule models (23.06–23.52 mm by 8.34–8.56 mm) shared 12 distinct seeds. All 120 archived baseline turns matched on all 96 prior columns. The bootstrap resamples matched seeds, preserving all six models together. It captures sampling variation within this model only.',477,10.4)
        self.para(492,'The treated feed and drum surfaces used friction 0.23, rebound coefficient 0.40, normal stiffness 8,000 N/m, and rolling parameter 0.008. The alternative used 0.25 and 4,000 N/m. A warning is a modeled opposing load of at least 0.5 N for at least 10 ms. A far miss is an empty turn with a fully released leader over 20 mm short at closure.',557,10.4)
        self.head(583,'Smallest useful physical check')
        self.para(605,'1. With a transparent guard and inert blanks of measured dimensions and mass, film the shoulder, outlet, rear wall, and drum from the side and above. Mark the rail phase. Keep the drum stationary for the initial transport check.',651,10.4)
        self.para(663,'2. Alternate the two drives at one, seven, and sixteen blanks. Record what clears the neck, forward and backward travel, and whether both ends sit below the closing edge. Stop on an unseated capsule. Only then compare actual single exits, stalls, and visible marks under guarded operation.',725,10.4)
names={REF:'12 Hz original',SYNC:'14 Hz together',CAND:'Inclined 5',FINE:'Inclined 7',WIDE:'14 Hz / 30 mm neck'}
if __name__=='__main__':
    p=Paper(None)
    p.first();p.second();p.third();p.profiles();p.fourth();p.fifth()
    p.c.save()
    print(p.dest)

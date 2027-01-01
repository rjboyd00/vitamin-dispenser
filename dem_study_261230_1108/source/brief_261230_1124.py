"""Generate a reader-facing brief from the audited run tables."""
from summary_261230_1121 import *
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
        self.dest=ROOT/datetime.now().strftime('capsule_dynamics_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.c=Canvas(str(self.dest),pagesize=(612,792))
        self.c.setAuthor('Open vitamin dispenser study');self.c.setTitle('Capsule motion and contact calibration')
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
        self.txt(574,770,f'{self.pg:02d}   /   04',9,'B',teal,'r')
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
    def link(self,y,source,url,what):
        self.txt(38,y,source,10.4,'B',teal,lim=185)
        self.c.linkURL(url,(38,792-y-3,222,792-y+11),relative=0,thickness=0)
        self.para(y,what,y+27,10,ink,226,348)
    def intro(self):
        q=self.q
        self.start('Design choice','Keep both groove exits in contention',
            'The discrete element method (DEM) did not make individual pile outcomes more consistent. The leading design changed at every resolution. Measure capsule rebound against the hardware before selecting a chute.')
        self.head(153,'How often did the drum deliver two clean singles?')
        self.para(175,'Each row reuses 192 starting piles across 12 hard-capsule profiles. Each pile gets two commands, stopping on a stall. Each command must complete with one exit and no sustained opposing-force warning.',212,10.6)
        table=[]
        for i,us in enumerate(STEPS):
            a,b=[one(q.r.by_design,us=us,design=k) for k in DESIGNS];m=q.r.pairs[i]
            table.append([f'{us} µs',f"{a['pairs']} / 192",f"{b['pairs']} / 192",f"{m['difference_pp']:+.1f}",f"{m['lower']:+.1f} to {m['upper']:+.1f}"])
        self.table(223,[78,99,99,116,144],['Step','Short exit','Parent','Gap in points','95% interval'],table,24,(3,))
        self.para(364,'Gap = short minus parent in percentage points. Intervals use 20,000 paired bootstrap draws of 16 seed blocks, keeping all 12 profiles together. They describe sampling variability under these assumptions. These intervals exclude uncertainty about real hardware.',405,10.1,slate)
        self.head(435,'A shorter drop changes the failure mode')
        a,b=[one(q.r.by_design,us=5,design=k) for k in DESIGNS]
        self.table(450,[145,65,65,65,65,65,66],['5 µs, 192 starts','Turns','Empty','Stall','Flags','Multi','Ordered'],
          [[k,*[r[t] for t in ('turns','empty','stalls','flags','multiple','ordered')]] for k,r in zip(DESIGNS,(a,b))],25)
        self.para(546,'G140-L04 has a 9 mm exit ramp ending 2 mm above the drum. G140 has a 12 mm exit ramp ending 7.5 mm above it. Both share the same upstream channel and two pocket sizes. Flags can overlap stalls. Ordered counts pairs with the first waiting capsule seated and delivered on each turn.',605,10.5)
        consistent=all(one(q.r.by_design,design=DESIGNS[0],us=u)['empty']<one(q.r.by_design,design=DESIGNS[1],us=u)['empty'] and one(q.r.by_design,design=DESIGNS[0],us=u)['stalls']>one(q.r.by_design,design=DESIGNS[1],us=u)['stalls'] for u in STEPS)
        top='The short exit gave fewer empty turns and more stalls at every step.' if consistent else 'The short exit reduced empty turns at all four steps. At 5 µs its earlier stall disadvantage reversed.'
        m=q.r.pairs[6]
        self.info(627,102,'A higher count at one resolution can be misleading',
          top+f" Between 12.5 and 5 microseconds, {m['switches']} of 192 short-exit piles switched between success and failure. The same pile can change even when the total looks steady.",True)
    def gridpanel(self,x,u):
        self.txt(x,182,f'{u} microseconds',12,'B',navy)
        self.txt(x+158,207,'Capsule against capsule',9.7,'B',slate,'c')
        levels=[.4,.65,.9]
        for j,z in enumerate(levels):
            self.txt(x+93+j*64,227,f'{z:.2f}',10,'B',ink,'c')
        self.txt(x+2,227,'Wall',10,'B',ink)
        for i,w in enumerate(levels):
            self.txt(x+2,258+i*43,f'{w:.2f}',11,'B',ink)
            for j,p in enumerate(levels):
                v=one(self.q.grid,us=u,rebound=str(w),particle_e=p)['pairs']
                t=v/39;bg=Color(.93-.9*t,.96-.55*t,.96-.58*t)
                self.rect(x+62+j*64,235+i*43,62,41,bg)
                self.txt(x+93+j*64,261+i*43,v,15,'B',white if t>.61 else navy,'c')
    def contacts(self):
        q=self.q
        self.start('Contact sensitivity','Where does rebound matter most?',
          'The rebound coefficient is the ratio of outgoing to incoming normal speed in a simple impact. Each cell below counts clean pairs out of the same 48 piles, with wall and capsule rebound varied separately.')
        self.head(146,'G140-L04   /   Clean pairs out of 48')
        for x,u in [(38,25),(314,12.5)]:self.gridpanel(x,u)
        self.para(385,'Wall includes the bottle, cover, guide, and drum. Darker cells show more clean pairs. All nine settings use the same nominal sliding and rolling inputs. The coefficients are hypothetical.',423,10.25,slate)
        self.head(449,'How the three contact assumptions compare')
        rows=[]
        for prop,label in [('wall','Sliding on hardware'),('roll','Rolling resistance'),('rebound','Rebound on all contacts')]:
            a,b=[one(q.r.factors,property=prop,us=u) for u in (25,12.5)]
            rows.append([label,f"{a['low']} to {a['high']}",f"{a['low_pairs']} to {a['high_pairs']}",f"{b['low_pairs']} to {b['high_pairs']}"])
        self.table(464,[178,104,126,128],['Varied parameter','Low to high','25 µs pairs','12.5 µs pairs'],rows,23,(2,))
        self.para(578,'This separate experiment crossed two values for each of the three factors. Each endpoint pools four settings on 48 piles, giving 192 evaluations per endpoint. Rebound changed the most outcomes at both steps. These endpoint ranges differ in size.',621,10.3)
        result=[r for r in q.ranges if r['us']==12.5 and r['level'] in (.4,.9,'0.4','0.9')]
        a,b,c,d=[z['pairs'] for z in result]
        self.info(644,88,'Which collision to measure first',
           f'At 12.5 microseconds, raising hardware rebound from 0.40 to 0.90 changed clean pairs from {a} to {b} out of 144. Changing capsule-to-capsule rebound gave {c} to {d}. Each comparison averages across the three settings of the other contact.')
    def replay(self):
        q=self.q
        self.start('Trajectory check','One starting pile, two different outcomes',
          'In this selected size 00 example, the finer simulation brought the first capsule to the lip better aligned. It then tipped as the following capsule arrived. The earlier arrival did not lead to successful seating.')
        img,=(ROOT/'replay').glob('step_comparison_*.png')
        self.c.drawImage(str(img),38,792-140-319,536,319,preserveAspectRatio=True)
        self.head(491,'Did the new model make the original 12 piles more consistent?')
        rows=[]
        for name,t in [('Original MuJoCo','original'),('Independent DEM','primary')]:
            m=one(q.r.cross,solver=t);rows.append([name,*[m[k] for k in ('coarse','middle','fine','switched')]])
        self.table(505,[165,77,77,86,131],['Simulation','50 µs','25 µs','12.5 µs','Piles switching'],rows,25)
        self.para(602,'The three middle columns count clean pairs. Switching counts piles whose outcome changed at least once. The two models disagreed on six piles at both 50 and 25 microseconds despite identical totals. They disagreed on five at 12.5 microseconds.',645,10.4)
        self.info(662,72,'Control the starting conditions',
          'Shifting the vibration phase by just 0.01 radians switched 21 of 48 outcomes at 12.5 microseconds. Both the starting state and integration settings affect the result.',True)
    def evidence(self):
        self.start('Evidence and limits','What the published data actually measure',
          'I found measurements for intact capsules as a group, shell films, coated tablets, and tablet compacts. The individual dry contact properties of filled hard capsules on a printed groove remain unverified.')
        self.head(152,'Primary sources   /   Select a source to open it')
        self.link(180,'Jezerská et al. 2022','https://doi.org/10.1016/j.powtec.2022.117525','Hard gelatin capsules on a vibrating conveyor. The arrangement of the fill affected how the capsules moved.')
        self.link(220,'Bulk data, samples C1–C8','https://bsc.jednoduse.cz/properties-of-bulk-materials/','Effective internal friction angles of 21.5° to 31.4° represent a pile. Their tangents cannot identify a single wall or capsule coefficient.')
        self.link(260,'Hancock et al. 2010','https://pubmed.ncbi.nlm.nih.gov/19782738/','Sliding friction ranged from 0.00 to 0.74 across dosage forms and surfaces. This broad range pools different contact pairs.')
        self.link(300,'Butkevičs and Kanaška 2021','https://www.iitf.lbtu.lv/sites/iitf/files/2023-09/Magistrantu_konference_2021-inzenierzinatnes%20%281%29.pdf#page=19','A tablet sliding on smooth polyvinyl chloride gave 0.43 and 0.31 at different humidities. These set the hardware friction test endpoints.')
        self.link(340,'Ketterhagen et al. 2010','https://doi.org/10.1016/j.ijpharm.2010.03.039','Tablet and model material runout tests gave dimensionless rolling resistance of 0.004 to 0.013. Capsules can roll differently.')
        self.link(380,'Bharadwaj et al. 2010','https://pubmed.ncbi.nlm.nih.gov/20887778/','Tablet and compact rebound ranged from 0.4 to 0.9. These endpoints make a broad sensitivity test. The actual capsule range is unknown.')
        self.head(432,'What the numerical checks establish')
        self.para(455,'The nominal contact law uses sliding friction 0.30, rolling resistance 0.008, and target rebound 0.65. Sliding speed loss and rolling energy loss matched those inputs on ideal flat surfaces. At a 5 microsecond step, a 0.40 m/s impact gave a speed ratio of 0.651 end-first, 0.673 flat, and 0.517 at a 1° tilt.',515,10.6)
        self.para(535,'The model assumes smooth, rigid capsules with fixed, centered mass. It omits the shell seam, loose fill motion, surface texture, and adhesion. A warning requires opposing loads of at least 0.5 N for 10 ms involving moving hardware. It cannot predict dents, cracks, or leakage.',592,10.6)
        self.info(619,111,'Before building the dispenser',
          'Film inert filled capsules rebounding from a flat sample of the intended surface. Measure normal speeds just before and after impact for flat, tilted, and end-first landings. Record sliding down an incline and barrel roll on a level surface. Keep a separate set of fills for checking the model.')
    def export(self):
        self.intro();self.contacts();self.replay();self.evidence();self.c.save();print(self.dest)
if __name__=='__main__':Paper(Comparison()).export()

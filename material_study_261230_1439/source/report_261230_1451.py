"""Generate a reader-facing brief from the audited run tables."""
from analysis_261230_1449 import *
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
        self.dest=ROOT/datetime.now().strftime('surface_selection_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.c=Canvas(str(self.dest),pagesize=(612,792))
        self.c.setAuthor('Open vitamin dispenser study');self.c.setTitle('Damping and friction in a capsule dispenser')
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
    def lead(self):
        q=self.q
        self.start('Material selection','Reduce bounce while keeping the path slick',
            'Start with a smooth working face over a damping layer. The two highlighted rows target a rebound speed ratio of 0.40. The smooth face uses a sliding coefficient of 0.25 and stiffness of 4,000 N/m. The stiffer face uses 0.23 and 8,000 N/m.')
        self.head(154,'Can it deliver five in a row?')
        self.para(174,'Each row starts from the same 96 fresh piles. Clean means one exit on every command, with no stop or opposing-load warning. Failures can overlap. Each number counts piles.',213)
        names=[('reference','Hard reference'),('drum_elastic','Grippy, flexible drum'),('drum_damped','Drum, damping only'),('drum_smooth','Smooth, damped drum'),('all_smooth','Smooth, all eight zones'),('low23','Stiffer face, all eight zones')]
        def cells(tag,key,title):
            r=q.get(tag,key)
            return [title,r['passed'],r['stall'],r['timeout'],r['repeat_empty'],r['flag']]
        self.table(211,[171,56,58,68,108,75],['Contact change','Clean','Stall','Timeout','Empty twice*','Warning'],
            [cells('extended',k,t) for k,t in names],22,(4,5))
        self.para(381,'* Two or more consecutive completed turns with no exit. A stop ends the trial early, which limits opportunities for this failure to occur. A run can fail with a single empty turn.',417,9.6,slate)
        a,b,c=[q.get('extended',k) for k in ('reference','drum_smooth','all_smooth')]
        self.info(423,80,'Even the best result left most runs short of five clean deliveries',
            f"The stiffer face gave {q.get('extended','low23')['passed']} clean runs versus {c['passed']} for the smooth face. On both surfaces every empty turn had the same warning sign. No remaining capsule center had reached the lip by closure. Inspect the feed upstream of the drum.")
        self.head(535,'How the two-command test compares')
        self.para(555,'These 144 matched piles were separate from the screen and the five-command test. The first four rows were in the main comparison. The last two are exploratory.',592)
        rows=[]
        for k,label in names:
            r=q.get('placement' if k in ('all_smooth','low23') else 'compare',k)
            rows.append([label,r['passed'],r['stall'],r['timeout'],r['dry'],r['flag']])
        self.table(589,[171,56,58,68,108,75],['Contact change','Clean','Stall','Timeout','Any empty','Warning'],rows,19,(4,5))
        self.para(738,'Both tables use a 12.5 microsecond step. The full breakdown and per-profile results are in the data package.',744,9.2,slate)
    def sites(self):
        q=self.q
        self.start('Placement','Which surfaces are worth changing?',
            'Both drum sizes share the eight colored zones. All dimensions stayed fixed.')
        self.c.drawImage(str(ROOT/'geometry/contact_zones_261230_1443.png'),23,792-506,width=566,height=393,preserveAspectRatio=True,mask='auto')
        self.head(525,'The whole drum outperformed either patch alone')
        t=[('compare','reference','Hard reference','None'),('placement','rim_smooth','Smooth outer drum','8'),('placement','pocket_smooth','Smooth pocket','6, 7'),
            ('compare','drum_smooth','Smooth whole drum','6–8'),('placement','ramp_elastic','Grippy ramp','1'),
            ('compare','all_elastic','Grippy everywhere*','1–8'),('placement','rim_grip_faced','Grippy rim on smooth path','1–8')]
        rows=[]
        for tag,k,label,z in t:
            r=q.get(tag,k)
            rows.append([label,z,r['passed'],r['stall'],r['dry'],r['flag']])
        self.table(539,[174,52,78,66,91,75],['144 piles, two turns','Zones','Clean','Stall','Any empty','Warning'],rows,19,(3,))
        self.para(707,'* Everywhere means zones 1–8 only. The mixed case uses the smooth law on zones 1–7 and higher grip on the outer drum with the same low rebound target. Bottle walls, other guides, the housing, and capsule pairs kept the reference law.',741,9.5,slate)
    def friction(self):
        q=self.q
        self.start('First contact and sliding','Less rebound only solves part of the problem',
           'I tracked how far the capsule moved away from its first drum contact in the next 8 milliseconds. The four cases reached the same incoming positions and speeds. The chute stayed unchanged.')
        self.head(151,'Median peak separation from the first contact plane')
        for j,(name,k) in enumerate([('Hard reference','reference'),('Grippy, flexible drum','drum_elastic'),('Damping only','drum_damped'),('Smooth, damped drum','drum_smooth')]):
            r=one(q.hit,case=k,zone='any',ms=8)
            x=r['median_mm']
            y=181+26*j
            self.txt(38,y,name,10.5,'B',navy)
            self.rect(170,y-9,236,10,pale)
            self.rect(170,y-9,x*236,10,[slate,rust,'#579891',teal][j])
            self.txt(467,y,f'{x:.3f} mm',10,'B',ink,'r')
            self.txt(574,y,f"{r['over_1mm']} over 1 mm",9.6,'A',slate,'r')
        self.para(285,'Of 144 piles, 124 reached the drum within 1.30 seconds. First hits landed on the exterior in 103, the floor in 12, and the sides in 9. The smooth drum reduced separation in 123 of 124. This moving-plane measure includes rotation, vibration, and neighboring contacts.',331,10.4)
        self.head(353,'How much added friction can the drum tolerate?')
        self.para(373,'Each cell counts runs out of 72 matched piles. Only the drum changes. Both rebound speed ratios (e) use an effective stiffness of 4,000 N/m and a rolling coefficient of 0.008.',410)
        rows=[]
        for mu in (.25,.30,.40,.50,.60):
            lo,hi=[one(q.sweep,e=e,mu=mu) for e in (.4,.55)]
            rows.append([f'{mu:.2f}',lo['passed'],lo['stall'],lo['dry'],hi['passed'],hi['stall'],hi['dry']])
        self.rect(38,413,78,21,pale);self.rect(116,413,229,21,light);self.rect(345,413,229,21,fawn)
        self.txt(230,427,'LOW REBOUND    e = 0.40',9,'B',teal,'c');self.txt(459,427,'MODERATE REBOUND    e = 0.55',9,'B',rust,'c')
        self.table(434,[78,72,65,92,72,65,92],['Friction','Clean','Stall','Any empty','Clean','Stall','Any empty'],rows,21,(0,))
        a=one(q.sweep,e=.65,mu=.3)
        self.para(578,f"On these same 72 starts, the hard reference gave {a['passed']} clean pairs, {a['stall']} stalls, and {a['dry']} runs with an empty turn. The friction coefficient here applies to sliding contact in the model. No sharp cutoff follows from this grid.",619,10,slate)
        self.info(631,100,'Target low rebound and low friction together',
            'For a first coupon, aim for a normal rebound speed ratio e near 0.40 and a sliding coefficient around 0.25–0.30. These are screening targets. A tilted impact can transfer energy into rotation. In a simulated flat-plate test the smooth law gave ratios of 0.403 end-on, 0.429 flat, and 0.307 at a 1° tilt.')
    def evidence(self):
        q=self.q
        self.start('Confidence and next test','What to measure before building a drum',
          'Use inert filled capsules. Compare a hard coupon, exposed thermoplastic polyurethane (TPU), and TPU under a smooth skin. Support each as it would be in the part. Recess the insert so all three faces sit flush.')
        self.info(143,84,'First test the surface pair',
           'Film impacts near 0.4 m/s, the median first-contact speed here. Include end-on, broadside, and slightly tilted landings. Measure sliding along the capsule axis and rolling across it separately. A skin may change the rebound as well as the friction.')
        self.head(255,'Sensitivity to simulation step')
        def fmt(r):return f"{r['passed']} / {r['stall']}"
        rows=[]
        for k,t in [('reference','Hard reference'),('drum_damped','Drum, damping only'),('drum_smooth','Smooth, damped drum'),('all_smooth','Smooth, all eight zones'),('low23','Stiffer face, all eight zones')]:
            g=[one(q.res,case=k,us=u) for u in [25,12.5,5]]
            rows.append([t,*map(fmt,g),g[1]['changed_vs_finest']])
        self.table(269,[177,69,77,69,144],['Clean / stalls in 48 piles','25 µs','12.5 µs','5 µs','Changed at 5 µs*'],rows,20,(3,4))
        self.para(406,'* Piles with different pass or fail results at 12.5 and 5 microseconds. The command clock stays fixed. A stable average can hide changes on individual piles.',441,9.8,slate)
        self.head(461,'How much confidence to place in the result')
        def interval(tag,name):
            r=one(q.contrasts,batch=tag,us=12.5,case=name,metric='passed')
            return f"{r['pp']:+.1f} points ({r['low']:+.1f} to {r['high']:+.1f})"
        self.para(482,f"Across five commands, the smooth face on all zones gained {interval('extended','all_smooth')} versus the hard reference. The stiffer face gained {interval('extended','low23')}. Their head-to-head gap was only {q.diff['pp']:+.1f} percentage points ({q.diff['low']:+.1f} to {q.diff['high']:+.1f}). The data do not resolve which is better.",538,10.4)
        self.para(547,'These 95% intervals resample matched groups across 12 long hard-capsule profiles. They omit uncertainty in the contact law, print, and geometry. The model treats the capsules as rigid. A warning means opposing contacts of at least 0.5 N for 10 ms involving the drum. Damage was not modeled.',603,10.2,slate)
        self.head(624,'Why the choice of filament remains open')
        self.link(645,'Printed TPU friction study','https://www.mdpi.com/2227-7080/14/9/536','Steel sliding against printed TPU at 5 N gave substantial variation by infill. Capsule loads and surfaces differ.')
        self.link(681,'Siraya Tech rebound data','https://siraya.tech/pages/roamr-tpu-air-hr-85a-tds','A printed grade showed 48% rebound across several hardness values in a plunger test. Hardness alone cannot specify this contact.')
        self.link(716,'3M 5421 facing example','https://www.3m.com/3M/en_US/p/dc/v000151164/','A 0.17 mm facing on both sides would consume 0.34 mm of clearance. Bench concept for inert blanks only.')
    def render(self):
        self.lead();self.sites();self.friction();self.evidence()
        self.c.save()
        print(self.dest)

def readout(name):
    path=sorted((ROOT/'analysis').glob(name+'_2*.csv'))[-1]
    def value(k,v):
        if k in ('zone','case','batch','design','metric','reference','baseline','candidate'):return v
        try:return int(v)
        except ValueError:return float(v)
    with path.open() as f:return [{k:value(k,v) for k,v in r.items()} for r in csv.DictReader(f)]
class Tables:
    def __init__(self):
        self.main=readout('summary')
        self.sweep=readout('sweep')
        self.hit=readout('impacts')
        self.res=readout('resolution')
        self.contrasts=readout('contrasts')
        self.diff=one(readout('head_to_head'),metric='passed')
    def get(self,tag,name):return one(self.main,batch=tag,case=name,us=12.5)
if __name__=='__main__':Paper(Tables()).render()

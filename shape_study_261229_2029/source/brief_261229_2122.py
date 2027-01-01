"""Illustrated brief for the archived experiment. Narrative sections refer to these exact runs."""
from analysis_261229_2121 import Study,ROOT,step_checks,datetime,Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
for code,mac,linux in [('A','Arial','DejaVuSans'),('B','Arial Bold','DejaVuSans-Bold')]:
    path=Path('/System/Library/Fonts/Supplemental')/(mac+'.ttf')
    if not path.exists():path=Path('/usr/share/fonts/truetype/dejavu')/(linux+'.ttf')
    pdfmetrics.registerFont(TTFont(code,str(path)))
navy='#103345'; ink='#253F4B'; slate='#476574'; teal='#006D65'; mint='#E0F4EE'; rust='#A53D1A'
peach='#FFF0E7'; pale='#F1F6F7'; white='#FFFFFF'; light='#CEDFE2'
class Brief:
    def __init__(self):
        self.dest=ROOT/datetime.now().strftime('shape_study_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.pdf=Canvas(str(self.dest),pagesize=(612,792))
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.pdf.setTitle('How pill shape changes the feed mechanism')
        self.page=0
    def box(self,x,y,w,h,c):
        self.pdf.setFillColor(HexColor(c));self.pdf.rect(x,792-y-h,w,h,fill=1,stroke=0)
    def text(self,x,y,s,sz=10,f='A',color=ink,right=False,limit=536):
        s=str(s)
        assert pdfmetrics.stringWidth(s,f,sz)<=limit+.1,(s,sz,limit)
        self.pdf.setFillColor(HexColor(color));self.pdf.setFont(f,sz)
        (self.pdf.drawRightString if right else self.pdf.drawString)(x,792-y,s)
    def para(self,y,s,stop,sz=10.8,x=38,w=536,c=slate):
        lines=simpleSplit(s,'A',sz,w)
        for i,line in enumerate(lines):
            baseline=y+sz*1.35*i
            assert baseline<=stop,(s,baseline,stop)
            self.text(x,baseline,line,sz,'A',c,limit=w)
    def start(self,section,title,sub):
        if self.page:self.pdf.showPage()
        self.page+=1
        self.box(0,0,612,6,teal)
        self.text(38,32,'BOTTLE-FED DRUM    /    '+section.upper(),9,'B',teal)
        self.text(574,32,'SIMULATION     •     29 DEC 2026',9,'B',slate,True)
        self.text(38,67,title,23,'B',navy)
        self.para(90,sub,123,11.5)
        self.box(38,752,536,1,light)
        self.text(38,770,'Open vitamin dispenser     /     Rigid-body simulation     /     No physical trials',9,'A',slate)
        self.text(574,770,f'0{self.page}    /    05',9,'B',teal,True)
    def heading(self,y,s):self.text(38,y,s,14,'B',navy)
    def callout(self,top,h,title,s,warn=False):
        color=rust if warn else teal
        self.box(38,top,536,h,peach if warn else mint)
        self.box(38,top,3,h,color)
        self.text(52,top+20,title,11.4,'B',color)
        self.para(top+38,s,top+h-8,10.4,52,508,navy)
    def table(self,y,widths,cols,rows,bold=(),height=23,sz=10):
        assert sum(widths)==536
        for j,row in enumerate([cols]+rows):
            x=38
            self.box(38,y,536,height,navy if not j else mint if j-1 in bold else pale if j%2 else white)
            for i,(s,w) in enumerate(zip(row,widths)):
                self.text(x+w-7 if i else x+7,y+height/2+.34*sz,s,sz if j else sz-.55,
                    'B' if not j or not i or j-1 in bold else 'A',
                    white if not j else teal if j-1 in bold else navy,i>0,w-12)
                x+=w
            y+=height
        self.box(38,y,536,.6,light)
    def still(self,name):
        self.pdf.drawImage(str(ROOT/name),38,792-136-353,536,353)
    def save(self):
        assert self.page==5
        self.pdf.save()
        print(self.dest)
def compare(b,d,t):
    b.start('Design decision','Use a pocket sized for the pill',
        'The strongest result was for short capsules. Shortening the pocket and adding guides prevented the double releases seen with the long slot. Round tablets still missed many turns.')
    b.heading(148,'First clean drop   /   out of 16 fresh bottle fills per row')
    for i,(p,label,v,new) in enumerate([('long','Long capsule','offset','Offset funnel'),('short','Short capsule','rails','Short slot + guides'),
                    ('oval','Oval','pocket','Flat pocket'),('disc','Round tablet','coin_ledge','On edge')]):
        other='rails' if p=='disc' else 'reference'
        dt=t if p=='disc' else d
        a,z=[dt.stats(p,k,True)['clean'] for k in (other,v)]
        y=164+i*50
        b.box(38,y,536,46,pale if i%2==0 else white)
        b.text(47,y+18,label,11,'B',navy)
        b.text(47,y+34,new,9.5,'A',slate)
        for j,(result,color) in enumerate([(a,slate),(z,teal)]):
            for k in range(16):b.box(197+k*20,y+9+j*16,17,11,color if k<result else light)
            b.text(561,y+19+j*16,f'{result}/16',10,'B',color,True)
    b.box(38,374,10,10,slate);b.text(54,383,'Comparison design',9.7,'B',slate)
    b.box(197,374,10,10,teal);b.text(213,383,'Alternative shown under each shape',9.7,'B',teal)
    b.para(405,'The first three rows use the original long pocket for comparison. The round-tablet row compares the flat tablet pocket with a deeper upright pocket on a separate set of 16 fills. Each pair starts with identical positions and orientations.',449,10.5)
    b.heading(475,'Two consecutive clean drops proved harder')
    rows=[]
    for p,label,v,alt in [('long','Long capsule','offset','Offset funnel'),('short','Short capsule','rails','Short + guides'),
        ('oval','Oval','pocket','Flat pocket'),('disc','Round tablet','coin_ledge','On edge')]:
        data=t if p=='disc' else d
        a,z=[data.stats(p,k) for k in ('rails' if p=='disc' else 'reference',v)]
        rows.append([label,alt,str(a['complete_clean_fills'])+'/16',str(z['complete_clean_fills'])+'/16',
                     str(a['multi'])+' to '+str(z['multi'])])
    b.table(486,[115,118,92,101,110],['Shape','Alternative','Baseline','Alternative','Multi-drop turns'],rows,[1],23,10)
    b.para(620,'A clean turn completes, releases one unique item, and has no sustained opposing force flag. A stall or timeout ends the fill. Multi-drop counts include all turns attempted, up to two per fill.',655,10)
    b.callout(666,72,'Next design choice',
       'Keep the original drum for the long capsule. Prioritize the 12.5 mm short-capsule pocket and tapered guides for a transparent test fixture. Check both doubles and missed drops using inert pieces.')
def short(b):
    b.start('Short capsules','The long groove can hold two',
       'Both views come from the same simulated starting pile. The front view hides the second capsule. The side cutaway shows why the usable pocket length matters.')
    b.still('shape_short_s1101_261229_2119.png')
    b.para(508,'Selected fill 1101 at 1.32 seconds. Two short capsules later crossed the outlet on the left, and one crossed on the right. The amber guides narrow the feed along the shaft.',541,9.9)
    b.heading(566,'What changed for the 11 × 7.8 mm capsule')
    b.para(587,'The usable pocket length fell from 24.6 to 12.5 mm. The channel narrowed from 9.92 to 8.90 mm between its straight walls. Tapered side guides leave a 12.90 mm gap just above the drum. The outer drum remains 44 mm in diameter and 24.6 mm wide.',630)
    b.callout(654,81,'More single drops, with a remaining pinch risk',
       'On 16 fresh fills, the original design had 4 double drops and 12 stops on the first turn. The new design had 13 single drops and 3 stalls. One of those singles tripped the force flag, leaving 12 clean turns. Only 7 fills passed both turns.')
def disc(b):
    b.start('Round tablets','An upright tablet clears the drum',
       'The tablet is 11.2 mm in diameter and 6.5 mm thick. The deep pocket accepts the thickness along the shaft. The guides help present the tablet on its edge.')
    b.still('round_tablet_s1501_261229_2121.png')
    b.para(508,'Selected fill 1501. The flat version stalled before reaching the loading position. The upright version seated one tablet. The guide, ledge, and pocket all changed together.',542,9.9)
    b.heading(566,'Results over two requested turns per fill')
    rows=[]
    t=Study('roundcheck')
    for v,label in [('rails','Flat with guides'),('coin_ledge','Upright with ledge')]:
        r=t.stats('disc',v)
        rows.append([label,r['turns'],r['single'],r['empty'],r['stall'],r['pinch'],r['clean']])
    b.table(578,[145,67,67,62,62,66,67],['Design','Turns','Singles','Empty','Stalls','Flags','Clean'],rows,[1],22,10)
    b.callout(662,77,'The remaining problem is unreliable feeding',
        'The upright design avoided stalls in these trials, but 18 of 32 turns were empty. The flat version attempted fewer turns because stalls ended the run. A force flag can occur during a stall or a completed turn.',True)

def geometry(b,d,t):
    b.start('Geometry comparison','Four shapes, four starting geometries',
       'The same 44 mm drum envelope can accept different grooves. These dimensions are simulated candidates. Verify the actual pill dimensions and print tolerances before making inserts.')
    b.heading(145,'Working dimensions in millimeters')
    models=[('Long capsule','23.4 × 8.56',d,'long','reference'),('Short capsule','11 × 7.8',d,'short','rails'),
            ('Oval','18 × 10 × 7',d,'oval','pocket'),('Round on edge','11.2 × 6.5',t,'disc','coin_ledge')]
    rows=[]
    for label,pill,study,p,v in models:
        r=study.stats(p,v)
        rows.append([label,pill,*[f'{r[k]:.2f}' for k in ['active_slot_mm','straight_width_mm','depth_mm','guide_gap_mm']],
                     'Flat' if study.configs[p,v]['flat'] else 'Round'])
    b.table(157,[110,93,67,68,61,69,68],['Model','Pill size','Length','Width','Depth','Inlet','Floor'],rows,(),23,10)
    b.para(291,'Length runs along the shaft. Width is the distance between straight walls, below the flared entrance. Depth runs from the 22 mm drum radius to the lowest point of the pocket. Inlet is the available gap along the shaft. Round tablet size gives diameter × thickness.',345,10.4)
    b.heading(369,'Five feed and pocket variants   /   clean first turns out of 12')
    s=Study('rescreen')
    tests=[('Original pocket and shelf','reference'),('Sized pocket, original shelf','pocket'),
           ('Sized pocket with side guides','rails'),('With guides and open funnel','open'),('With guides and offset ledge','offset')]
    rows=[[desc]+[s.stats(p,v)['clean'] for p in ['long','short','oval','disc']] for desc,v in tests]
    b.table(382,[230,70,76,74,86],['Mechanism','Long','Short','Oval','Round'],rows,(),22,10)
    b.para(532,'These are repeats of the selection screen using the higher collision limit. Candidate selection used the preliminary screen, so the highest count here may differ from the alternative tested on fresh fills. The round column uses a flat tablet orientation for each resized pocket.',586,10.4)
    b.heading(606,'A separate test of round tablets')
    e=Study('edge')
    b.para(627,'The flat pocket with guides gave 0 clean turns in 12 fresh starts. A deeper pocket feeding tablets on edge gave 4 with an open funnel and 7 with an offset ledge. Turning the tablet edge 90° across the drum produced 12 empty turns. A wider, shallower flat pocket gave 3 clean turns.',682,10.4)
    b.para(703,'Changing several features together tests the whole design. The round-tablet comparison cannot isolate the contribution of the ledge, guide taper, or tablet orientation.',736,10.4)
    assert [e.stats('disc',v)['clean'] for v in ['rails','coin','coin_ledge','edge','relief']]==[0,4,7,0,3]
def reliability(b,d,t):
    b.start('Reliability','What changed at a finer time step?',
       'I reran the first eight matched fills per shape at 0.125 ms instead of 0.25 ms, starting at the shutter release. A different status or exit count counted as a changed outcome.')
    checks=step_checks(d,Study('fine'))+step_checks(t,Study('roundfine'))
    assert sum(x['changed_outcome'] for x in checks)==30
    labels=['Long • original','Long • offset','Short • original','Short • guided','Oval • original','Oval • sized','Round • original','Round • flat','Round • flat, second test','Round • upright, second test']
    rows=[[title,rec['coarse_clean'],rec['fine_clean'],rec['changed_outcome']] for rec,title in zip(checks,labels)]
    b.table(133,[213,101,105,117],['First turns per design','Clean at 0.25','Clean at 0.125','Changed / 8'],rows,[3,9],19.5,10)
    b.callout(362,82,'Thirty of 80 outcomes changed',
        'The 80 comparisons use 40 distinct piles, each tested in two designs. Clean or unclean classification changed 18 times. Short capsules gave 6 clean turns at each step size with guides, but four of the eight individual outcomes changed.',True)
    b.heading(473,'Model assumptions and checks')
    b.para(495,'Each trial starts under gravity from a packed shuttered bottle. The 18 Hz vibration has a peak of 1.9 g per driven axis and fades during a 560 ms loading pause. The motor torque limit is 0.012 N·m. The shaft stays fixed, and the sweeper is off. All surfaces use a friction coefficient of 0.30.',549,10.4)
    b.para(560,'A stall requires less than 2° of progress over 200 ms near the torque limit. Each body counts once below the outlet, sampled every 5 ms. Opposed forces of at least 0.5 N on a pill for 10 ms trigger a flag. This threshold has no measured link to damage. No flexible shells, seams, surface wear, or measured friction are included.',623,10.4)
    b.para(635,'All four pre-aligned shapes exited in gravity controls. A preliminary contact warning led to a full rerun with the convex collision limit raised from 35 to 150. The force solver used up to 50 iterations. The results are sensitive to the numerical settings, and the physical dispenser remains untested.',687,10.4)
    b.para(699,'Before a full build, film inert replicas entering a transparent test slot. Compare angles and bridging with the simulation, then check new fills after fixing the model settings.',726,10.4)
    b.text(38,740,'MuJoCo reference    /    Convex collision iteration limit',9.4,'B',teal)
    b.pdf.linkURL('https://mujoco.readthedocs.io/en/stable/XMLreference.html#option-ccd-iterations',(38,47,326,63),relative=0)
if __name__=='__main__':
    a=Brief()
    d=Study('validation')
    t=Study('roundcheck')
    compare(a,d,t);short(a);disc(a);geometry(a,d,t);reliability(a,d,t);a.save()

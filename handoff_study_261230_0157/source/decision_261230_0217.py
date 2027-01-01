"""Build the illustrated report for this archived experiment."""
from score_261230_0208 import *
from resolution_261230_0215 import Resolution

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
        self.dest=ROOT/datetime.now().strftime('groove_handoff_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.pdf=Canvas(str(self.dest),pagesize=(612,792))
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.pdf.setTitle('From the groove to the pocket')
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
        self.text(38,32,'BOTTLE DISPENSER    /    '+section.upper(),9,'B',teal)
        self.text(574,32,'SIMULATION     •     30 DEC 2026',9,'B',slate,True)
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

def fig(b,pattern,top,h,w=536,x=38):
    path,=ROOT.glob(pattern)
    b.pdf.drawImage(str(path),x,792-top-h,w,h,preserveAspectRatio=True)
FIXED=['flat','low','G140','low-T14','low-L04','G140-L04']
NAMES=['Flat slide','Original V','G140','V with fins','V + low lip','G140-L04']
def p1(b,s):
    b.start('Prototype choice','Test the short exit with a fixed cover',
        'G140-L04 led six fixed designs for delivery in arrival order. A flat slide gave more runs of five clean drops, but stalled more often. A time-step test changed the ranking on a smaller panel. See page 5.')
    fig(b,'engineering/channel_g140_l04_261230_0210.png',127,271)
    b.heading(427,'Five requests on each of 48 new fills   /   12 profiles')
    rows=[]
    for k,n in zip(FIXED,NAMES):
        e=s.inputs['verify',k]
        rows.append([n,*[e[t] for t in ('all_clean','all_ok','attempts','misses','stalls','warnings_pinch')]])
    b.table(440,[114,85,73,62,68,64,70],['Design','Five clean','In order','Turns','Empty','Stall','Pinch'],rows,(5,),20)
    b.para(599,'Five clean requires five completed single exits without pinch warnings. In order also requires the first waiting capsule to sit fully in the pocket at closure and exit alone. Order is a measure of controlled handoff. All pieces in a fill are the same product. A stall ends the run. Pinch warnings can overlap stalls.',653,10.2)
    b.callout(663,73,'The main failure was a missing arrival',
        'All 76 empty G140-L04 turns had no waiting capsule center past the lip at closure. The track sometimes failed to supply the pocket. An empty turn alone cannot distinguish a bridge from a late arrival.',True)
def p2(b,s):
    b.start('Geometry','Lower the lip and ease the last 9 mm',
        'The main slope is 27.5°. The last 9 mm of horizontal travel descends at 12.4°. Its floor ends 2 mm above the drum crown. The same groove profile serves two pocket sizes with different cover heights.')
    fig(b,'engineering/sections_g140_l04_261230_0208.png',121,365)
    b.heading(513,'What changed in the controlled comparison')
    b.para(538,'In 48 variants on two parent grooves, a 9 mm exit gave 96 successful two-request runs out of 144. The 17 mm exit gave 74. Lip heights of 2, 3, 5, and 8 mm above the drum gave 46, 47, 38, and 39 successful pairs out of 72 each. These screening counts reuse six piles.',593,10.55)
    b.para(608,'The chosen 9 mm exit and 2 mm lip improved G140 from 6 to 13 ordered five-turn runs on new fills. Twelve fills improved and five regressed. The same change on the original V reduced its ordered result from 7 to 5. The transition interacts with the upstream groove.',662,10.55)
    b.callout(675,62,'Keep the test insert adjustable',
        'Retain the original ramp for a direct comparison. Use a positive axial locator and allow inspection of the lip and pocket before running inert blanks.')
def p3(b,s):
    b.start('Kinematics','A capsule can reach the lip and still tip',
        'This matched replay compares the high cover with the parent G140 groove. It illustrates a failure found during selection. The drawing on page 2 shows the subsequent G140-L04 variant.')
    fig(b,'movie/handoff_bh1_s8202_261230_0206.png',118,327)
    b.heading(471,'A useful distinction between alignment and delivery')
    b.para(495,'The coral capsule crosses the lip at 28.4° to the shaft under the high cover and at 22.8° in G140. At closing, the difference has grown to 58.6° versus 4.2°. The first trial stalls. In the second, the following capsule rests above the seated piece while that piece exits.',555,10.6)
    b.para(563,'On the later 48 fills, the guide-fin design aligned 31 of 36 first arrivals to within 15° of the shaft. G140-L04 aligned 17 of 39. Yet the fin design produced only three fully ordered five-turn runs, compared with 13 for G140-L04. Aligning more arrivals did not ensure repeated feeding.',622,10.6)
    b.callout(642,88,'Bench test the handoff separately from bulk feeding',
        'First load an aligned line by hand and record transfer into the pocket. Then feed the same blanks from the bottle. Record arrival, seating, follower contact, and each outlet crossing. A top view and a side view help distinguish two tilted capsules from one seated piece.')
def p4(b,s):
    b.start('Sensitivity','How much should we trust the results?',
        'The sweep covered 278 distinct geometry combinations. Reusing starting piles makes differences easier to interpret. It does not establish physical reliability or a universal optimum.')
    b.heading(139,'Paired sensitivity checks   /   Ordered pairs out of 12')
    rows=[]
    labels=['Nominal','Half time step','Sliding friction 0.18','Sliding friction 0.45','Six pieces','Half vibration','Tighter guide','Rolling + torsional drag']
    for v,title in zip(['ref','fine','slick','dry','low','quiet','tight','roll'],labels):
        row=[title]
        for k in ['low','low-L04','G140','G140-L04']:
            if v=='ref':
                a=[r for r in s.group('verify',k) if r['pill'] in TRAIN and r['seed'] in (8601,8602) and r['turn']<=2]
                row.append(counts(a,2)['pairs'])
            else:row.append(s.inputs['sensitivity',k+'.'+v]['pairs'])
        rows.append(row)
    b.table(152,[188,90,92,73,93],['Model change','Original V','V + low lip','G140','G140-L04'],rows,(0,),20)
    b.para(351,'Each case uses six original profiles and two seeds. Six-piece packs change the pile as well as its weight. The other cases retain the same starting poses. All perturbations are assumptions. A different time step can change a close contact and rearrange the pile.',398,10.3)
    b.heading(425,'Follow-up   /   Can a moving cover keep the groove filled?')
    rows=[]
    for title,tag,k in [('Fixed','verify','G140-L04'),('Yielding center','relief','float0.0'),('2.5 mm lift','relief','float2.5')]:
        a=s.inputs[tag,k];rows.append([title,a['all_clean'],a['all_ok'],a['attempts'],a['misses'],a['stalls'],a['warnings_pinch']])
    b.table(438,[137,80,67,58,64,60,70],['Cover','Five clean','In order','Turns','Empty','Stall','Pinch'],rows,height=20)
    b.para(537,'All three reuse the same 48 fills. The yielding strip resists upward motion. The lift adds two strokes per pause. Pinch counts are force warnings. Zero multiple exits across the 5,431 simulated turns in this study does not rule out double drops in hardware.',584,10.25)
    b.callout(602,125,'Where finite element analysis belongs',
        'Start with measured slide, roll, rebound, and pile motion on actual printed surfaces. The force warning has no calibrated link to shell damage. Use local finite element analysis for the rim and capsule only after measuring force versus displacement, wall thickness, and the onset of permanent damage. Recheck on different blanks. A whole-bottle shell model would still need those measurements.',True)

def p5(b,check):
    b.start('Model audit','The same pile can change outcome',
        'We reran two requests at a third resolution. Packing, contact parameters, and sensor intervals stayed fixed. The motor normally updates at each step. We also tested it at a fixed rate.')
    b.heading(138,'Two ordered deliveries   /   Same 12 starts per design')
    rows=[]
    for label,v in zip(('Original V','V + low lip','G140','G140-L04'),[v for v in check.summary if v['metric']=='ordered']):
        rows.append([label,*[v[t] for t in ('base','half','quarter','changed_2_3','any_change')]])
    b.table(154,[120,74,79,80,96,87],['Geometry','250 µs','125 µs','62.5 µs','Last change','Any change'],rows,(3,),24,10.4)
    b.para(296,'The first three columns count successes at each step in microseconds. Last change counts starts that switched result from 125 to 62.5 microseconds. Any change compares all three. For the first two requests, the clean count and the stricter in-order count agreed on every start in this check.',360,10.45)
    b.callout(366,89,'Fixing the motor update rate did not resolve the disagreement',
        'Fixing motor updates at 4,000 per second changed none of the G140-L04 pair results within each resolution. Force warnings still varied across resolutions (1, 4, and 0 across both turns). Checking contact every physics step instead of every millisecond changed no warning classifications in these 68 attempts.',True)
    b.heading(484,'The smallest useful physical test')
    b.para(510,'1    Film inert capsules on the printed groove. Measure breakaway angle, sliding speed, roll distance, and rebound. Measure vibration at the rail under load. Use these data to adjust the contact model.',553,10.5)
    b.para(566,'2    Load two capsules by hand, then repeat with loose fills. Film the same lip from above and from the side. Track first arrival, angle, full seating, contact with the follower, and every outlet crossing.',610,10.5)
    b.para(623,'3    Keep separate test fills out of calibration. Compare miss and stall counts, crossing times, and failure locations. Inspect the shell after every suspected pinch. Repeat at different fill levels.',668,10.5)
    b.callout(675,63,'Keep the cover fixed for this test',
        'A yielding strip rescued 10 starts but lost 8 that already worked. That small net change on reused piles gives little reason to add a moving part yet.')
if __name__=='__main__':
    from timing_check_261230_0217 import check
    total, clocks, changed = check()
    assert total.stats['commands']==5431 and not total.stats['multiple']
    assert [x['sampled_flags'] for x in clocks]==[1,4,0] and changed==8
    assert all(x['flags_changed']==x['changed_by_clock']==0 for x in clocks)
    q=Resolution()
    for key in ('low','low-L04','G140','G140-L04'): q.compare(key)
    assert all(p[v+'_ordered']==p[v+'_clean'] for p in q.paths for v in ('base','half','quarter'))
    b=Brief()
    for page in (p1,p2,p3,p4):page(b,q.study)
    p5(b,q)
    b.save()

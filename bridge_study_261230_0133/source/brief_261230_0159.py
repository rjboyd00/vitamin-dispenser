"""Build the illustrated report for this archived experiment."""
from summary_261230_0148 import *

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
        self.dest=ROOT/datetime.now().strftime('feed_mechanisms_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.pdf=Canvas(str(self.dest),pagesize=(612,792))
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.pdf.setTitle('Capsule feeders and rotating pockets')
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
        self.text(574,770,f'0{self.page}    /    06',9,'B',teal,True)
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
        assert self.page==6
        self.pdf.save()
        print(self.dest)

def fig(b,pattern,top,h,w=536,x=38):
    path,=ROOT.glob(pattern)
    b.pdf.drawImage(str(path),x,792-top-h,w,h,preserveAspectRatio=True)
def results_table(b,y,series,bold=(),height=22):
    data=[]
    for name,rs in series:
        e=event(rs)
        data.append([name,e['first'],e['both'],e['turns'],e['empty'],e['stalls'],e['flags']])
    b.table(y,[184,55,57,58,60,58,64],['Feed or mechanism','First','Both','Turns','Empty','Stalls','Pinch'],data,bold,height)
def front(b,s):
    b.start('Feed path','A cover helps capsules enter lengthwise',
        'Test a covered V chute with an adjustable fixed roof and a cradle drum. The flat slide kept the track full but stalled more often. Even the lifted cover delivered five clean turns in only 7 of 24 new fills.')
    fig(b,'diagrams/approach_261230_0146.png',122,250)
    b.para(388,'Same 16 size 00 capsules at release, projected from the side at the end of loading. Orange identifies the capsule in the pocket. The right view uses the 13.5 mm cover. Lines mark long axes. Capsules at different depths overlap in this projection.',424,10)
    b.heading(447,'72 matched fills per design   /   Two consecutive requests')
    results_table(b,459,[('Original vertical track',s.base),('Flat inclined slide',s.flat),('Covered V, 13.5 mm',s.roof),('Covered V, 15.5 mm',s.tall)],(3,))
    b.para(589,'First and Both count fills with one or two consecutive clean deliveries. A clean delivery completes the turn, releases exactly one capsule, and has no sustained pinch warning. A stall ends a run. Empty, stalls, and pinch count attempted turns. Warnings can overlap stalls.',631,10.2)
    b.callout(653,78,'Equal numbers of clean pairs hide two different problems',
        'The taller cover and the flat slide each passed 44 fills. On 15 fills only the cover passed. On 15 others only the slide passed. The cover reduced stalls from 28 to 8 but allowed 33 empty turns. Both still need a check before release.')
def angles(b,s):
    b.start('Orientation','Where the groove helps',
        'In 48 matched fills with the same V groove, the first arrival aligned on 6 fills with no cover and 41 with a 13.5 mm cover. Six covered fills had no arrival. The larger comparison below includes 24 more fills.')
    b.heading(139,'Inclined slide   /   First approach on each of 72 fills')
    rows=[]
    for name,rs in [('Flat slide',s.flat),('13.5 mm cover',s.roof),('15.5 mm cover',s.tall)]:
        e=event(rs)
        rows.append([name,e['first_crossings'],e['first_aligned'],72-e['first_crossings'],f"{e['lined']} / {e['passing']}"])
    b.table(151,[126,85,89,90,146],['Feed','Reached','Aligned','No arrival','All aligned / arrivals'],rows,(1,))
    b.para(260,'At a plane 12 mm upstream of the lip, an aligned capsule points within 15° of the slide direction. Reached counts fills with a crossing during the first request, including initial settling. The last column counts each capsule once over two requests. A capsule can cross high above the floor on the open slide.',311,10.3)
    b.heading(338,'Vertical feed   /   Three ways to guide the queue')
    fig(b,'groove/groove_views_261230_0147.png',351,260,300)
    b.para(374,'Out of 48 matched fills, the original track gave 18 clean pairs. Lowering the transition into the straight section gave 7. Raising it to create a deeper channel gave 13.',452,10.3,356,216)
    b.para(469,'When a capsule was already seated, a closely spaced, aligned neighbor was informative. Two clean turns followed in 24 of 26 cases with that neighbor and 14 of 48 without it.',569,10.3,356,216)
    b.para(579,'This association reuses the same fills across three geometries.',621,9.8,356,216)
    b.callout(637,92,'Geometry for a removable cover',
        'Test a 29° slide with 45° banks and a 0.4 mm center flat. The cover spans 27–28 mm horizontally. Clearance starts at 21 mm and tapers over 10 mm to 13.5 or 15.5 mm. Trim the edges where the fixed roof joins the banks. Use the same pocket for each size group.')
def metering(b,s):
    b.start('Metering','A disc, a half-pipe, or the cradle?',
        'The flared disc gained five clean pairs and lost three against the drum. The shell designs caused more pinch warnings. Keep the cradle for feed testing and the flared disc as a comparison.')
    fig(b,'disc/metering_disc_261230_0143.png',126,224)
    fig(b,'diagrams/shells_261230_0146.png',351,134)
    b.heading(504,'Same overhead track   /   48 matched fills per row')
    rows=[('Cradle drum',s.get('fresh','still.free')),('Straight disc',s.get('disk','disk.straight')),('Flared disc',s.get('disk','disk.flare'))]
    rows.extend((label,s.get('tube',k+'.still.free')) for k,label in [('shallow','138° shell'),('half','180° half-pipe'),('lip','222° shell')])
    results_table(b,515,rows,(0,2),20)
    b.para(678,'The disc turns about a vertical spindle. The shell rotates about its length. Both use the same drive torque limit, with different leverage and inertia. On the 13.5 mm covered feed, the flared disc passed 13 of 24 pairs and the drum passed 15. The shell views show one reference fill at loading.',734,10.4)
def agitation(b,s):
    b.start('Bridging','Moving a bridge can create a jam',
        'On the first 30 fills, the rake reduced empty turns from 20 to 12 but increased stalls from one to four. All 13 stalls across the four ungated designs began with an incompletely seated capsule.')
    fig(b,'diagrams/feeder_motion_261230_0135.png',126,352)
    b.heading(501,'Fresh fills   /   48 starts, first two requests, no holdback')
    results_table(b,513,[('Fixed entrance',s.get('fresh','still.free')),('Downward rake',s.get('fresh','rake.free')),
        ('Eccentric roller',s.get('rotary','eccentric')),('Staggered rollers',s.get('rotary','staggered'))],(1,))
    b.para(644,'The roller and staggered pair also failed to park on 2 and 5 commands, respectively. These stopped before release and are separate from stalls. The broader and shorter lifters gave 16 and 14 clean pairs out of 30 in the initial screen, versus 16 for the rake and 14 with the entrance fixed.',702,10.4)
    b.para(717,'Every design retained the same frame vibration. A fixed entrance has no additional moving bar.',741,10)
def gate(b,s):
    b.start('Holdback','Lift the next capsule before closing',
        'A side brake could hold the next capsule against the drum. Adding upward motion helped separate the two. The improvement in contact did not translate into more clean pairs in this comparison.')
    fig(b,'diagrams/hoist_sequence_261230_0138.png',127,232)
    b.heading(381,'First request with rake   /   25 seated cases per option')
    rows=[]
    for label,tag,k in [('No holdback','screen','free'),('Side brake','stops','brake'),('Angled finger','stops','finger'),('Lifting pad','hoist','hoist')]:
        rs=[r for r in s.get(tag,'rake.'+k,1) if r['seated']]
        assert len(rs)==25
        rows.append([label,sum(r['follower_wheel_ms']>0 for r in rs),int(statistics.median(r['follower_wheel_ms'] for r in rs)),f"{statistics.median(r['follower_Nmm'] for r in rs):.2f}"])
    b.table(393,[153,119,125,139],['Restraint','Contact / 25','Median ms','Resistance, N·mm'],rows,(3,),20)
    b.para(511,'Contact means another capsule touched the drum during its first 45° of closure. Resistance is the median peak opposing torque from other capsules, averaged over 10 milliseconds. The lifting pad used a higher assumed friction coefficient than the brake. The comparison combines both changes.',559,10.15)
    b.para(581,'On 48 fresh fills with a rake, the lifting pad reduced contact from 28 to 14 of 35 seated first turns. In each design 24 of 48 fills delivered two clean turns. The pad reduced pinch flags from 12 to 1 on the first two commands, with 11 stalls in each design.',626,10.25)
    b.callout(646,86,'Two blocked beams can still mean two different capsules',
        'A two-beam check missed 6 of 15 stalls in a replay. In five, different capsules interrupted each beam. A third beam and one retry still left 4 stalls in 41 flat-slide commands with the lifting pad. Treat an unresolved reading as a failed dispense.',True)
def durability(b,s):
    b.start('Reliability','Five turns expose repeated failures',
       'On 24 new fills, a lifted cover completed five clean requests 7 times, compared with 3 for a yielding cover and 1 for a fixed cover. The lifted cover still produced 43 empty turns in 113 attempts.')
    b.heading(142,'Five requests per fill   /   A stop ends the sequence')
    cases=[('Flat slide','long','flat'),('13.5 mm cover','long','roof'),('15.5 mm cover','long','roof.tall'),
        ('15.5 mm + lift','floating','roof.tall.moving.2.5'),('Fixed, new fills','replicate','roof.tall'),
        ('Yielding, new fills','replicate','roof.tall.moving.0.0'),('Lifted, new fills','replicate','roof.tall.moving.2.5')]
    rows=[]
    for label,tag,k in cases:
        e=event(s.get(tag,k,5))
        rows.append([label,*[e[t] for t in ['piles','both','five','turns','empty','stalls','flags']]])
    b.table(155,[151,46,47,50,56,61,61,64],['Design','Fills','Two','Five','Turns','Empty','Stalls','Pinch'],rows,(6,),21)
    b.para(342,'Two and Five count uninterrupted clean runs from the start. Both moving covers can yield under a 0.18 newton drive limit. The lifted version adds two 2.5 mm pulses per pause. Both require a narrower moving panel to clear the side banks.',385,10.3)
    b.heading(412,'The ranking changed with a smaller simulation step')
    b.table(425,[188,116,116,116],['Clean pairs / 24','Flat slide','13.5 mm','15.5 mm'],
            [['0.250 milliseconds',15,15,18],['0.125 milliseconds',18,13,15]],height=21)
    b.para(507,'These runs use identical starting piles and a finer time step after release. Contact and friction have no physical calibration. The model omits shell deformation, adhesion, manufacturing tolerances, and actuator mounting.',553,10.3)
    b.para(576,'A pinch warning means at least 0.5 newton of opposing normal force for 10 milliseconds on a capsule, involving a moving part. It is a screening rule with no measured damage threshold. Zero observed multiple exits in this study cannot rule out doubles with different capsules.',624,10.3)
    b.callout(641,91,'Smallest useful physical test',
        'Test inert blanks in a transparent fixture with a flat insert and two fixed V-cover heights. Record stalls and empty turns separately. A full-width moving cover would overlap the banks by 0.3 mm at 15.5 mm clearance or 2.3 mm at 13.5 mm. The simulator allows that overlap.',True)
if __name__=='__main__':
    s=Study();b=Brief()
    for kind,aligned,arrivals in [('vee',6,48),('roof',41,42)]:
        e=event(s.get('rail transfer',kind))
        assert (e['piles'],e['first_aligned'],e['first_crossings'])==(48,aligned,arrivals)
    for k,n in [('roof.tall',1),('roof.tall.moving.0.0',3),('roof.tall.moving.2.5',7)]:
        assert event(s.get('replicate',k,5))['five']==n
    for page in (front,angles,metering,agitation,gate,durability):page(b,s)
    b.save()

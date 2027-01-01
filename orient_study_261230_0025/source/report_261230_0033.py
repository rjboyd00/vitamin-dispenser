"""Build the illustrated report for this archived experiment."""
from analyze_261230_0032 import *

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
        self.dest=ROOT/datetime.now().strftime('capsule_alignment_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.pdf=Canvas(str(self.dest),pagesize=(612,792))
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.pdf.setTitle('Capsule alignment, chute shape, and drum translation')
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
        self.text(574,32,'SIMULATION     •     30 DEC 2026',9,'B',slate,True)
        self.text(38,67,title,23,'B',navy)
        self.para(90,sub,123,11.5)
        self.box(38,752,536,1,light)
        self.text(38,770,'Open vitamin dispenser     /     Rigid-body simulation     /     No physical trials',9,'A',slate)
        self.text(574,770,f'0{self.page}    /    07',9,'B',teal,True)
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
        assert self.page==7
        self.pdf.save()
        print(self.dest)

def image_at(b,relative,y,height):
    b.pdf.drawImage(str(ROOT/relative),38,792-y-height,536,height)
def results(r,key,sub='all',tag=MAIN):
    return metrics(list(r.seq(tag,key,sub).values()))
def change(r,x,y,what='two',sub='all',tag=MAIN):
    return next(e for e in r.contrast(tag,x,y,sub) if e['measure']==what)
def difftext(q):
    return f"{q['delta']*100:+.1f} points (95% interval {q['lo']*100:+.1f} to {q['hi']*100:+.1f})"
def codes(v):
    return {'fixed':'Locked','zero':'Centered','Y':'Axial','Z':'Vertical','YZ':'Both axes'}[v]
def front(b,r):
    b.start('Chute selection','How much guidance helps a long capsule?',
        'Start with the symmetric straight track for hard capsules. It reduced stalls and pinch flags compared with the direct taper. Keep the shelf as a comparison for oil. The moving support has no clear advantage.')
    image_at(b,'figures/chute_pockets_261230_0027.png',124,339.5)
    b.heading(486,'48 starting piles per row   /   No commanded translation')
    rows=[]
    for k in WAYS:
        a=results(r,k+'.cradle.fixed')
        rows.append([k.title(),*[a[j] for j in ('aligned','clean','two','stall','empty','flags','multi')]])
    b.table(498,[81,68,69,72,55,63,61,67],['Chute','Aligned','First clean','Both clean','Stall','Empty','Pinch','Multiple'],rows,bold=(2,),height=22,sz=9.8)
    b.para(650,'“Aligned” requires a capsule near the pocket and within 15° of the shaft at the end of loading. A clean turn finishes with one exit and no pinch flag. “Both” requires two consecutive clean turns. All other columns describe the first turn. Pinch flags can overlap stalls.',686,10.35)
    b.para(710,'The cases below the drawing share the cradle, a level shaft, and frame vibration. The 48 starts include eight profiles in four size groups. The drawing shows the 23.52 × 8.34 mm example.',740,10.25)
def cavities(b,r):
    b.start('Chutes and cavities','Separate the chute from the pocket',
        'I screened every combination of five chutes and three pocket shapes on 24 matched piles. The follow-up retested all five chutes with the cradle and three with a flat-bottomed pocket.')
    b.heading(143,'Screen   /   Clean first turns out of 24')
    rows=[]
    for k in WAYS:
        vals=[results(r,k+'.'+g+'.fixed',tag='screen') for g in ['standard','cradle','scoop']]
        rows.append([k.title(),*[a['clean'] for a in vals],sum(x['aligned'] for x in vals),sum(x['stall'] for x in vals)])
    b.table(155,[96,82,76,70,110,102],['Chute','Standard','Cradle','Scoop','Aligned / 72','Stalled / 72'],rows,bold=(2,),height=22)
    b.para(305,'The last two columns pool all three pockets. Each group of 72 reuses 24 starting piles. The cradle adds two lower bevels and widens the opening. The scoop extends the trailing ramp. Pocket depth and axial length stay fixed within each size group.',346,10.4)
    b.heading(368,'Fresh starts   /   Does the cradle improve on a flat floor?')
    rows=[]
    for w in ['direct','shelf','track']:
        a,z=[results(r,w+'.'+g+'.fixed') for g in ['standard','cradle']]
        rows.append([w.title(),a['clean'],z['clean'],a['two'],z['two'],a['stall'],z['stall']])
    b.table(380,[76,67,84,67,83,74,85],['Chute','Flat 1','Cradle 1','Flat 2','Cradle 2','Flat stall','Cradle stall'],rows,height=23,sz=10)
    b.para(489,'Columns 1 and 2 count starts with a clean first turn and with two clean turns in a row, respectively. Stalls concern the first turn. Each cell is out of 48. All comparisons hold the frame shaker and motor constant.',532,10.4)
    b.heading(550,'Matched changes with the same cradle')
    q=change(r,'direct.cradle.fixed','track.cradle.fixed')
    e=change(r,'shelf.cradle.fixed','track.cradle.fixed')
    b.para(573,f"Changing from the direct taper to the track gained {q['gains']} two-turn successes and lost {q['losses']}. The difference was {difftext(q)}. From the shelf to the track the difference was {difftext(e)}. These are percentage points, conditional on the tested profiles.",619,10.4)
    b.callout(648,87,'What counts as a fair comparison?',
        'The shelf also changes the front and rear guide taper. The direct, straight, offset, and relief chutes use identical end guides. The comparison among those four isolates the transverse walls. The screen informed the selection of two chutes for the motion trials.')
def motion(b,r):
    b.start('Drum travel','Does moving the drum help it load?',
        'Y runs along the horizontal shaft. Z points upward in the housing. The trial moves the drum relative to the housing during the top pause. The same 18 Hz frame vibration is present in all five conditions.')
    b.heading(140,'First turn and two consecutive turns   /   48 starts per row')
    rows=[]
    for w in ['track','shelf']:
        for m in MODES:
            a=results(r,f'{w}.cradle.{m}')
            rows.append([w.title()+'   /   '+codes(m),*[a[k] for k in ['aligned','clean','two','stall','flags','empty','lock_fail']]])
    b.table(154,[141,59,52,55,50,53,60,66],['Motion','Aligned','First','Both','Stall','Pinch','Empty','Return*'],rows,bold=(0,5),height=20.5,sz=9.75)
    b.para(399,'Locked holds the drum center fixed. Centered uses the translating support with zero commanded stroke. Axial, vertical, and combined commands have 0.20 mm peak travel per active axis. *Return counts first turns stopped before rotation for failing to recenter.',439,10.25)
    b.heading(464,'Two clean turns   /   Hard capsules at least 21 mm long')
    rows=[]
    for w in ['track','shelf']:
        rows.append([w.title(),*[results(r,w+'.cradle.'+m,'long')['two'] for m in MODES]])
    b.table(478,[83,85,93,81,91,103],['30 starts','Locked','Centered','Axial','Vertical','Both axes'],rows,height=21,sz=10)
    b.para(561,'Five hard-capsule profiles had six starts each. With the straight track, both axes together gained one two-turn success over locked. The centered control did slightly better. Neither vertical-only nor axial-only travel improved on locked. The following time-step check tests this conclusion again.',600,10.4)
    b.callout(633,102,'The moving support is a simulation assumption.',
        'The existing fixed bearings have only 0.10 mm radial clearance. Vertical travel needs a translating shaft support. The fixed assembly supplied with this study illustrates the cavity and walls. Its bearings cannot provide the tested vertical travel. The solver stops a turn if return error reaches 0.025 mm or return speed reaches 1 mm/s.',True)
def refinements(b,r):
    b.start('Straight channel','Where should the track start narrowing?',
        'I changed the width and the height where the two sloping walls become parallel. A higher transition gives more straight channel above the bore. Each width is relative to the nominal diameter of its size group.')
    b.heading(142,'Screen   /   Clean first turns out of 20')
    rows=[]
    for w in [75,125,225]:
        rows.append([f'+{w/100:.2f} mm',*[results(r,f'track{w}h{z}.cradle.fixed',tag='spacing')['clean'] for z in [28,37,43]]])
    b.table(155,[157,126,127,126],['Total extra width','Z = 28 mm','Z = 37 mm','Z = 43 mm'],rows,height=23,sz=10.5)
    b.para(266,'The standard H24 track gives a 9.75 mm opening at a 37 mm transition height. The best alternate setting from this screen is 10.75 mm at 28 mm. The other size groups use the same allowances relative to their own nominal diameters.',308,10.45)
    b.heading(335,'Fresh piles   /   Change the channel and bottle lip')
    rows=[]
    for name,k in [('Original','nominal'),('Original, wider lip','nominal_wide'),('Shorter and wider','revised'),('Revised, wider lip','revised_wide')]:
        a=results(r,k,tag='confirm')
        rows.append([name,*[a[t] for t in ['aligned','clean','two','stall','empty','flags']]])
    b.table(347,[151,70,67,65,56,64,63],['20 starts','Aligned','First','Both','Stall','Empty','Pinch'],rows,bold=(0,),height=22,sz=10)
    b.para(479,'The lip is the opening along the shaft at the bottle joint. I tested 23.80 and 27.60 mm openings from identical packed poses at release. A centered 23.52 mm capsule has just 0.14 mm at each end in the original opening. A 25 mm oil model must tip or turn to pass that way.',519,10.45)
    b.heading(547,'Numerical check   /   Same channel, same poses')
    q=change(r,'nominal','fine_fixed',tag='confirm')
    z=change(r,'combined','fine_YZ',tag='confirm')
    b.para(569,f"Halving the step from 0.25 to 0.125 ms changed two-turn outcomes on {q['gains']+q['losses']}/20 locked starts and {z['gains']+z['losses']}/20 combined-motion starts. The locked total went from {q['before']} to {q['after']}. The combined total went from {z['before']} to {z['after']}. The step changes when the shutter opens.",612,10.45)
    b.callout(642,88,'Small sample, deliberately focused on long pieces.',
        'The 20 fresh piles represent four hard-capsule shapes and a rigid oil model, each with four starts. This test checks whether an apparent improvement survives new piles. Surface friction, shell compliance, and loading from a full retail bottle remain unverified.',True)
def ramps(b,r):
    b.start('Where empty turns start','The queue stopped above the straight track',
        'In the original 30 long hard-capsule piles, the straight track and locked cradle gave 20 empty turns in 60 commands. In every empty turn the lowest capsule center was above the channel entrance when loading ended.')
    b.heading(143,'Lower the start of one straight wall')
    b.para(165,'Both walls normally turn vertical 37 mm above the shaft. I lowered that point on one side to 29 mm, keeping the same lower track, guide spacing, and pocket. Both follow-up comparisons use a locked cradle and hard capsules at least 21 mm long.',208,10.5)
    pick={(q['study'],q['design']):q for q in positions(r)}
    cases=[(MAIN,'track.cradle.fixed','Original'),('ramps','left','Lower left'),('ramps','right','Lower right'),('rampcheck','original','Original'),('rampcheck','left','Lower left')]
    for y,label,ids in [(244,'Same 30 piles used to find the problem',cases[:3]),(416,'30 fresh piles for the better of the two changes',cases[3:])]:
        b.heading(y,label)
        rows=[]
        for study,k,n in ids:
            a=pick[study,k]
            rows.append([n,*[a[u] for u in ('clean','two','stall','empty','flags','all_n','all_clean')]])
        b.table(y+15,[103,53,51,54,60,55,82,78],['Walls','First','Both','Stall','Empty','Pinch','Attempts','Clean total'],rows,height=23,sz=10)
    b.para(371,'First, both, and the three failure columns use the original 30 starts. Stall, empty, and pinch describe the first turn. The last two columns count every attempted command, including second turns.',402,10.15)
    b.para(527,'Lowering the left transition cut first-turn misses from 12 to 2 on fresh piles. It also raised first-turn stalls from zero to six. The net gain was one extra pair of clean turns. A stalled run ends early, so the new geometry also had fewer attempted turns.',570,10.55)
    b.heading(602,'Where to intervene next')
    b.callout(617,111,'Keep a symmetric lower track and observe the queue at its entrance.',
        'On the original 30 piles, the lowest center on empty turns was 38.6–43.7 mm above the shaft. This localizes the missed loads upstream of the pocket. It does not identify the exact cause of each stoppage. A transparent wall at the transition would make the next test more informative than a larger drum stroke.')
def blockage(b,r):
    b.start('One matched jam','The next capsules stopped the drum',
        'This replay is from the initial screen. Two trials start with the same 16-piece pile and the same cradle. The sidewalls change. Both trials seat the same first capsule within 6° of the shaft.')
    image_at(b,'incident/blocked_drum_261230_0032.png',128,322)
    b.heading(477,'What resisted rotation?')
    b.para(499,'The offset passage let two following capsules touch the trailing rim and the opposite sloping wall. Their combined resistance reached the 12 newton-millimeter drive limit. The seated capsule contributed almost no resistance. The straight track released that same capsule.',545,10.7)
    b.heading(568,'How common was a stall after seating in the fresh test?')
    rows=[]
    for w in ['track','ledge']:
        a=results(r,w+'.cradle.fixed')
        rows.append([w.title(),a['seated'],a['stalled_seated'],a['exit_seated']])
    b.table(580,[116,104,160,156],['Cradle inlet','Seated','Seated then stalled','Seated then clean'],rows,height=21)
    b.para(667,'These counts use the first command of each of the 48 new piles. Seating is a geometric estimate. A stalled turn can occur even after a successful seat. The contact analysis above explains one specific jam and does not establish the cause of every stall.',714,10.5)
def boundaries(b,r):
    nt=sum(t['all_n'] for t in r.totals)
    b.start('Evidence limits','What the simulation can tell us',
        f'The study includes {nt:,} attempted commands on {len(r.shapes)} different models and {len(r.starts)} unique starting piles. Many configurations reuse the same pile. A single pooled yield would hide the effect of geometry.')
    rows=[]
    for label,k in [('19 mm class','H19'),('22 mm class','H22'),('24 mm class','H24'),('Oil model','G25')]:
        vals=next(a for a in profile_table(r) if a['drum']==k)
        rows.append([label,k,*[f"{vals[q]:.2f}" for q in ['pocket_span_mm','floor_before_bevel_mm','depth_mm','guide_gap_mm']]])
    b.table(133,[119,60,83,85,82,107],['Size family','Drum','Span','Width','Depth','Guide gap'],rows,height=22)
    b.para(264,'All dimensions are in millimeters. Width is measured between straight walls before the two lower chamfers. Each nominal size group keeps its own drum and guide pair. Profile sources and assumptions are detailed in the study notes.',305,10.45)
    b.heading(329,'What a clean command measures')
    b.para(351,'Each finished command must send exactly one piece through the outlet. Two independent monitors agree on the body identifiers. A pinch flag means opposing forces of at least 0.5 newton each on the same piece for at least 10 ms. This is a warning threshold. The model cannot estimate crushing or shell rupture.',399,10.5)
    b.heading(427,'Motion and numerical checks')
    rows=[s for t in r.by for g in r.by[t].values() for s in g]
    mx=lambda f:max(float(s[f]) for s in rows)
    ov=np.percentile([float(s['rotor_overlap_mm']) for s in rows],95)
    b.para(449,f"Maximum modeled travel was {mx('travel_y'):.3f} mm axially and {mx('travel_z'):.3f} mm vertically. The largest per-axis force was {mx('peak_drive_N'):.2f} newtons. The simulator stopped {sum(s['status']=='off_center' for s in rows)} commands for recentering. The 95th percentile of per-command peak rotor overlap was {ov:.2f} mm. This scale matters when judging small clearance changes.",498,10.5)
    b.para(523,'The 95% intervals resample matched piles within each profile. They account for the tested starting poses only. Unmeasured friction, softness, stickiness, and actual vibration could change both the counts and which design ranks first.',570,10.5)
    b.heading(594,'Smallest useful physical test')
    b.callout(608,115,'Start with inert replicas and a clear side plate.',
        'Use the H24 straight track. Film the first three pieces while counting exits independently. Measure vibration, fit, and slipping on the printed surface. Record stalls, empty turns, multiple exits, and visible marking separately. The modeled 16-piece reservoir and imposed shaker do not reproduce a full retail bottle. No trials justify unattended dosing.',True)
if __name__=='__main__':
    r=make()
    b=Brief()
    for section in [front,cavities,motion,refinements,ramps,blockage,boundaries]:
        section(b,r)
    b.save()

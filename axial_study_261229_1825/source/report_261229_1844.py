"""Generate the illustrated study brief from archived tables and recorded frames. Narrative descriptions and counts refer to the archived runs only."""
from evidence_261229_1838 import ROOT,get,rows,summary,sensitivity,paired,clean
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from itertools import groupby
from pathlib import Path
from datetime import datetime
from statistics import mean
import os
W,H=612,792
dark='#103344';muted='#42616D';sea='#006B62';mint='#DFF3ED';orange='#A04124';peach='#FBECE2'
line='#D7E3E4';soft='#F3F7F7';white='#FFFFFF'
for face,n in [('A','Arial'),('B','Arial Bold')]:
    file=Path('/System/Library/Fonts/Supplemental')/(n+'.ttf')
    if not file.exists():file=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans'+('-Bold' if face=='B' else '')+'.ttf')
    pdfmetrics.registerFont(TTFont(face,str(file)))

class Brief:
    def __init__(self):
        dest=ROOT/datetime.now().strftime('sweeper_study_%y%m%d_%H%M.pdf')
        if dest.exists():raise FileExistsError(dest)
        self.dest=dest
        self.pdf=Canvas(str(dest),pagesize=(W,H))
        self.pdf.setTitle('Can a sweeper seat one capsule?')
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.p=0
    def box(self,x,t,w,h,col):
        self.pdf.setFillColor(HexColor(col))
        self.pdf.rect(x,H-t-h,w,h,stroke=0,fill=1)
    def label(self,x,t,s,size=10,col=dark,f='A',right=False,limit=536):
        s=str(s)
        assert pdfmetrics.stringWidth(s,f,size)<=limit+.1,(s,size,limit)
        self.pdf.setFont(f,size)
        self.pdf.setFillColor(HexColor(col))
        (self.pdf.drawRightString if right else self.pdf.drawString)(x,H-t,s)
    def para(self,t,s,end,size=10.8,x=38,w=536,col=muted,f='A',leading=1.35):
        lines=simpleSplit(s,f,size,w)
        bottom=t+(len(lines)-1)*size*leading
        assert bottom<=end,(t,bottom,end,s)
        for i,ss in enumerate(lines):self.label(x,t+i*size*leading,ss,size,col,f)
    def begin(self,kicker,title,sub):
        if self.p:self.pdf.showPage()
        self.p+=1
        self.box(0,0,W,5,sea)
        self.label(38,31,'SINGLE-POCKET DRUM    /    '+kicker.upper(),9,sea,'B')
        self.label(574,31,'SIMULATION     •     29 DEC 2026',9,muted,'B',True)
        self.label(38,67,title,23,dark,'B')
        self.para(89,sub,121,11.4)
        self.box(38,752,536,1,line)
        self.label(38,771,'Open vitamin dispenser     /     Rigid-body study     /     No physical trials',9,muted)
        self.label(574,771,f'{self.p:02}    /    05',9,sea,'B',True)
    def title(self,y,title):
        self.label(38,y,title,14,dark,'B')
    def table(self,y,widths,headers,data,bold=(),h=23,sz=10):
        assert sum(widths)==536,sum(widths)
        for j,row in enumerate([headers]+data):
            assert len(row)==len(widths)
            x=38
            self.box(x,y,536,h,dark if not j else mint if j-1 in bold else soft if j%2 else white)
            for i,(w,v) in enumerate(zip(widths,row)):
                col=white if not j else sea if j-1 in bold else dark
                self.label(x+7 if i==0 else x+w-7,y+h/2+.34*sz,v,sz if j else sz-.45,col,
                     'B' if not j or i==0 or j-1 in bold else 'A',bool(i),w-12)
                x+=w
            y+=h
        self.box(38,y,536,.7,line)
        return y
    def note(self,t,h,title,text,warning=False):
        col=orange if warning else sea
        self.box(38,t,536,h,peach if warning else mint)
        self.box(38,t,3,h,col)
        self.label(51,t+19,title,11.2,col,'B')
        self.para(t+36,text,t+h-8,10.4,51,510,dark)
    def save(self):
        assert self.p==5
        self.pdf.save()
        print(self.dest)

def name(v):
    return {'plain':'Fixed drum','plain_slide':'Slide only','nudge':'Short nudge','nudge_slide':'Nudge + slide',
            'sweep':'Gentle sweep','sweep_slide':'Sweep + slide'}[v]
def compact(d):
    return {v:summary(d,v) for v in d.by}
def delta(p):
    return f"{p['mean_delta']*100:+.1f} percentage points (95% paired interval {100*p['lo']:+.1f} to {100*p['hi']:+.1f})"
def rate(v,n):return f'{v}/{n}'

def decision(b,d):
    b.begin('Design decision','Keep a short nudge in the model',
        'The 2.85 mm nudge is worth testing. Leave the extra moving parts out of the first prototype. The predicted benefit changed with the starting pile and the solver settings.')
    b.pdf.drawImage(str(ROOT/'blade_contact_261229_1838.png'),38,H-137-353,536,353)
    b.para(506,'Selected fill 722. The yellow tip contacts a tilted capsule while the drum pauses. The fixed drum stalled, and the nudge released one capsule. The side view hides the blade to reveal the orientation.',537,9.7)
    b.title(557,'What carried over to 80 new bottle fills?')
    p=paired(d,'plain','nudge_slide')
    b.para(578,f"The nudge and slide together completed five clean turns in {p['sum_b']} fills. The fixed drum did so in {p['sum_a']}. The difference was {delta(p)}. The combination avoided some stalls, but most fills still failed the five-turn test.",625,11)
    b.note(641,89,'Smallest useful next step',
        'Record the first capsule reaching a transparent, stationary test slot using inert replicas. Compare the incoming angle, height, and frequency of bridging with the model before committing to a sweeper drive. A printed surface coupon can also establish sliding and rolling behavior.')
def comparison(b,d,c):
    b.begin('Mechanism comparison','The initial lead shrank on fresh fills',
      'All four designs share the same 23.4 mm drum, sloped shelf, vibration, and loading pause. A clean turn completes with one outlet crossing and no sustained 0.5 N pinch flag.')
    b.title(144,'Independent comparison   /   80 matched starts per design')
    records=[]
    for v,r in compact(d).items():
        records.append([name(v),r['first_clean'],r['perfect_fills'],r['attempts'],r['singles'],r['empty'],r['stall'],r['pinch']])
    b.table(156,[112,61,64,58,61,61,58,61],['Mechanism','First /80','Five /80','Turns','Singles','Empty','Stalls','Flags'],records,[3],23,10)
    b.para(290,'The first two counts refer to fills. The remaining counts refer to attempted turns, up to five per fill. Stalls stop a run. Flags overlap other counts. All 1,228 attempts produced either zero or one outlet crossing.',329,10.2)
    b.para(333,'The combination alone completed five clean turns on 11 fills, and the fixed drum alone did so on 9. The other 60 agreed. Stalls fell from 45 to 31 fills, a difference of −17.5 percentage points (paired 95% interval −28.8 to −7.5). Empty turns increased as more turns were attempted.',386,10.5)
    b.title(409,'Earlier selection round   /   64 different matched starts')
    records=[]
    for v,r in compact(c).items():
        records.append([name(v),r['perfect_fills'],r['attempts'],r['stopped'],r['pinch'],
            r['attempts_with_blade_opp50mN_ms'] if c.variants[v]['blade'] else '—'])
    b.table(421,[132,72,68,74,70,120],['Mechanism','Five /64','Turns','Stops','Flags','Blade load events'],records,[3],21,10)
    b.para(585,'Blade load events count opposing normal loads of at least 0.05 N on the same capsule for 10 ms or more, with one coming from the blade. The gentle sweep hit its drive limit on 99 of 240 turns. The nudge did so on none of its 247 turns. Stops include one timeout on the gentle sweep.',636,10.3)
    b.note(651,81,'Sliding can center a capsule that already fits',
           'On 49 first turns with the same seated capsule in both runs, a late ±0.60 mm slide reduced mean absolute axial offset from 0.59 to 0.25 mm. Across all 64 fills, five-turn successes were 11 with the late slide and 17 with the fixed drum. This was a separate axial test.')
def numerical(b,ref,solver):
    b.begin('Reliability checks','Loading is sensitive to the simulation step',
        'Each column below counts clean first turns on the same 20 piles. The simulator starts from a gravity-packed bottle. The first two rows vary the time step from shutter release onward.')
    b.title(139,'Clean first turns out of 20')
    records=[]
    for d,tags,label,cap in [(ref,['base','half','quarter'],'From release',12),
                              (ref,['base','holdhalf','holdquarter'],'From pause',12),
                              (solver,['base','half','quarter'],'From release',50)]:
        for v in ['plain','nudge_slide']:
            records.append([label,name(v),cap,*[d.summary(key+'__'+v)['clean'] for key in tags]])
    b.table(151,[101,111,63,83,87,91],['Change step','Mechanism','Cap','0.5 ms','0.25 ms','0.125 ms'],records,[2,3],22,10)
    b.para(324,'Cap is the maximum number of solver iterations. In the pause tests, all runs used 0.5 ms until the drum stopped for loading. Matched states were checked using positions, velocities, solver warm starts, time, and vibration phase.',369,10.3)
    b.note(388,82,'Identical incoming states changed the picture',
        'Across both mechanisms, halving the step changed 22 of 40 first outcomes from release and only 2 of 40 from the pause. Halving it again changed 10 of 40 and 0 of 40, respectively. Those 40 outcomes come from 20 piles shared by both designs.',True)
    b.title(496,'Other assumptions changed the result, too')
    d=get('sensitivity')
    labels=[('nominal','Nominal'),('smooth','Friction 0.15'),('rough','Friction 0.45'),('roll','Add rolling resistance'),
            ('stiff','Stiffer contact'),('soft','Softer contact'),('lowshake','Vibration 1.4 g'),('static','No vibration')]
    for j,(tag,label) in enumerate(labels):
        x=38+(j%2)*273
        t=510+(j//2)*26
        b.box(x,t,262,24,soft)
        b.label(x+6,t+16,label,9.6,dark,'B')
        for i,v in enumerate(['plain','nudge_slide']):
            n=d.summary(tag+'__'+v)['clean']
            b.label(x+163+51*i,t+16,f'{n}/20',9.5,[muted,sea][i],'B',True)
            b.box(x+169+51*i,t+9,1.43*n,6,[muted,sea][i])
    b.para(631,'Gray shows the fixed drum. Green shows the nudge and slide together. Inputs are stress tests. The nominal 20-fill subset was particularly difficult. No row estimates a physical reliability rate.',659,10)
    n=sum(summary(solver,v)['samples_at_limit'] for v in solver.by)
    tot=sum(summary(solver,v)['contact_samples'] for v in solver.by)
    b.para(681,f'The 12-iteration cap was reached in 25.3% of sampled contact steps in the 80-fill comparison. On the smaller 50-iteration test, {n} of {tot:,} samples reached the cap. Changing from 0.25 to 0.125 ms still changed 14 of 40 outcomes. Full-bottle results remain sensitive to numerical settings.',734,10.3)

def recovery(b,d):
    b.begin('Feedback experiment','Check the slot before turning',
      'A simulated controller looks for a capsule at both ends of the slot. If either looks empty, it gives the pile one extra 560 ms vibration cycle, with or without a nudge. It stops if the slot still looks empty.')
    b.title(146,'One retry allowed   /   the same 80 fresh starts as page 2')
    labels=['Pulse, two points','Pulse, three points','Pulse + nudge, two','Pulse + nudge, three']
    records=[]
    for title,r in zip(labels,compact(d).values()):
        records.append([title,r['perfect_fills'],r['attempts'],r['attempts_with_retried'],r['unfilled'],r['stall'],r['pinch']])
    b.table(158,[153,61,61,60,91,53,57],['Retry policy','Five /80','Turns','Retries','Held back','Stalls','Flags'],records,[1],23,10)
    b.para(292,'Held back means no rotation after the retry. An additional virtual sensing point at the center caught all three false clearances observed with the nudge. The corresponding commands stopped before rotation. Neither policy delivered five clean drops in even one quarter of starts.',347,10.6)
    b.title(371,'What the retry contributed')
    b.para(392,'On the earlier 64 fills, the nudge recovered 9 of 26 first-turn misses versus 4 with vibration alone. On the 80 new fills, both recovered 3 of 17. This comparison isolates the first retry before differences in prior turns can change the pile.',444,10.6)
    b.note(462,94,'Two occupied ends can still mean two capsules',
       'In a deliberately arranged test, two 11 mm pieces fit in the 23.4 mm drum and blocked both end sensors. Both fell out together. This demonstrates a possible double feed. Its frequency in a randomly filled bottle is unknown. Use a size-matched pocket and count actual exits separately.',True)
    b.title(587,'A practical constraint on sensing')
    b.para(608,'The virtual light paths cross the pocket at 16.5 mm above the axis, 7.5 mm to either side of the center, with an optional central path. The simulation tests only intersection with the capsules. Solid drum walls would obstruct the paths. A physical sensor needs aligned holes or a view through a transparent wall.',676,10.6)
    b.para(691,'The geometry check is also imperfect. In fill 930, one tilted capsule cleared the outlet even though it initially protruded beyond the bore. A pre-turn image cannot verify the number delivered.',730,10.6)

def methods(b):
    b.begin('Interpretation and calibration','What must match the hardware',
        'These are screening experiments on smooth, rigid 23.4 × 8.56 mm capsules weighing 0.8 g. There are no measurements of the intended capsule, printed surfaces, or shaker in this study.')
    b.title(143,'Geometry and commands')
    b.para(163,'The 44 mm drum rotates under a sloped shelf. The 80-fill trials started with 17–21 capsules each. A shutter releases a gravity-packed pile. The frame receives 18 Hz acceleration along and across gravity, 1.9 g peak per axis, a quarter-cycle apart. It fades out near the end of the loading pause. The early axial test slides only the drum ±0.60 mm at 18 Hz for 440 ms, then recenters it.',245,10.4)
    b.para(249,'The rounded blade is 1.6 mm thick, spans 24.5 mm, and clears the drum by 0.7 mm. It starts 75 ms into the pause and advances for 160 ms, holds for 20 ms, and returns over 160 ms. The right nudge targets 2.85 mm at 0.12 N. The left sweep targets 12.61 mm at 0.055 N. A deeper 11.35 mm right sweep failed to retract on 5 of 24 pilot fills. Blade guide friction and slot edges are omitted.',329,10.4)
    b.title(352,'How to read the failure counts')
    b.para(372,'A stall means less than 2° of forward motion in 200 ms while near the 0.012 N·m torque limit for at least 90% of that interval. An exit is the first observed crossing by each capsule center below the outlet plane, sampled every 5 ms. The pinch flag requires opposing normal loads of at least 0.5 N, over 120° apart, on the same capsule for 10 ms. It cannot predict shell damage.',448,10.4)
    b.para(453,'At the nominal settings, simulated overlap reached 0.32 mm at the rotor and 0.27 mm at the blade. The 0.12 N nudge reached 0.32 N of instantaneous sampled contact load. No shell deformation, bearing friction, blade flex, backlash, surface texture, motor suspension, or optical errors were calibrated. The 95% intervals resample whole paired fills 20,000 times. They reflect fill variation only.',530,10.4)
    b.note(550,115,'Calibration before a full build',
         'Measure the dimensions and masses of several inert replicas. Film their slide onset, rolling, and rebound on the intended surface. Measure the actual shaker waveform. Match arrival heights and angles at the inlet before tuning the sweep. Freeze those settings, then compare new fills on video against predicted empty turns, single exits, multiple exits, and stalls. Keep observed damage separate.')
    b.para(685,'The contact model follows MuJoCo’s solver parameter definitions. A published cylindrical-tablet study motivates measuring sliding and rolling behavior. It supplies no capsule-specific coefficients.',715,9.6)
    for x,s,url in [(38,'MuJoCo  /  solver parameters','https://mujoco.readthedocs.io/en/stable/modeling.html#solver-parameters'),
                    (263,'Powder Technology  /  experimental calibration','https://www.sciencedirect.com/science/article/abs/pii/S0032591017309981')]:
        b.label(x,733,s,9.6,sea,'B')
        b.pdf.linkURL(url,(x,H-736,x+pdfmetrics.stringWidth(s,'B',9.6),H-722),relative=0)
if __name__=='__main__':
    b=Brief()
    d=get('confirm')
    decision(b,d)
    comparison(b,d,get('comparison'))
    numerical(b,get('refine'),get('solver'))
    recovery(b,get('occupancy'))
    methods(b)
    b.save()

"""Build the illustrated report for this archived experiment."""
from evidence_261229_2340 import *
from palette_261229_2333 import DRUMS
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
        self.dest=ROOT/datetime.now().strftime('drum_coverage_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.pdf=Canvas(str(self.dest),pagesize=(612,792))
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.pdf.setTitle('Inclination, chute geometry, and shared drum coverage')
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
        self.text(574,770,f'0{self.page}    /    08',9,'B',teal,True)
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
        assert self.page==8
        self.pdf.save()
        print(self.dest)

NAMES=['Farxiga 10 mg','Farxiga 5 mg','Zetia 10 mg','Zoloft 50 mg','Adderall 10 mg','Vitamin D3','Multivitamin proxy','Fish oil']

def show(b,name,top,h):
    b.pdf.drawImage(str(next(ROOT.glob(name))),38,792-top-h,536,h)
def sequence(g):
    return sum(map(complete,g))
def initial(g):
    return sum(clean(t[0]) for t in g)
def lead(b,d,cs):
    h=d['holdout']
    wall=cs['shelf']
    zero=h.subset(tilt=0)
    up=h.subset(tilt=15)
    b.start('Design decision','Start with a level shaft and a direct chute',
        'Keep the housing and shaft. Test upright pockets U028 and U051 with matched guides first. They share 13 of 16 parts. Long capsules and fish oil still need work.')
    show(b,'shortlist_cad/u028_sections*.png',127,335)
    b.heading(490,'What changed when the whole fixture tilted?')
    lines=[]
    for name,g in [('Level',zero),('15°',up)]:
        r=metrics(g)
        lines.append([name,r['commands'],r['clean'],r['both'],r['stalls'],r['multiple'],r['flags']])
    b.table(502,[76,65,86,85,66,80,78],['Shaft','Starts','First clean','Both clean','Stall 1','Multiple 1','Flag 1'],lines,height=22)
    b.para(587,'The same 64 profiles held out from chute selection had four starting piles each. Each retained its drum and guides. A clean command finished with exactly one exit and no sustained pinch flag. “Both” requires two clean commands in a row. The last three columns describe the first command only.',627,10.3)
    b.callout(646,90,'The wall shape and guide taper were tested together.',
        f"On one matched start per new profile at level, the direct path gave {wall['before']} clean first commands out of 64. The older stepped path gave {wall['after']}. The direct path removes the shelf and changes the guide taper. These tests do not isolate the effect of either change alone.")
def inventory(b):
    b.start('Fixed pockets','How much can a small set cover?',
        'I searched 237 fixed pockets against 24,091 distinct product IDs from a 2023 Korean registry snapshot. The optimizer maximizes geometric matches within this grid. Product counts give each ID equal weight.')
    show(b,'parts/drum_set*/drum_comparison*.png',126,366)
    b.heading(517,'Best geometric match count at each inventory size')
    frontier={int(r['drums']):r for r in csv.DictReader(next(ROOT.glob('coverage_261229_2337/front*.csv')).open())}
    ns=[1,3,5,8,12,19,24]
    b.table(529,[95]+[63]*7,['Drums',*ns],[['Product IDs',*[f"{int(frontier[n]['eligible']):,}" for n in ns]],
      ['Share',*[f"{float(frontier[n]['share']):.1%}" for n in ns]]],height=20,sz=9.5)
    b.para(609,'Each column is optimized separately. The best two by fit alone are U028 and A150 (5,712 IDs). I chose U051 over A150 for the trial pair because A150 struggled in motion. The eight use six guide gaps. Fit describes a seated position and cannot establish successful feeding.',644,10.25)
    b.callout(663,72,'How sensitive is 53.5% to the fit assumptions?',
         'Tightening the single-piece fit rules by 0.20 mm reduced the share to 35.3%. Relaxing them by 0.20 mm increased it to 61.7%. Actual printing tolerances are unknown.',True)
def evaluation(b,d,cs):
    h=d['holdout']
    b.start('Evaluation','Which pockets earned a closer look?',
        'The evaluation held out eight shapes per drum from the chute search. The table counts successful starts out of 32 per drum. Shape mix differs by drum, so the rows measure each drum and its assigned group together.')
    rows=[]
    match=Counter(r['set8'] for r in csv.DictReader(next(ROOT.glob('bodies_*/map*.csv')).open()))
    for k in KEYS:
        g,h15=[h.subset(drum=k,tilt=a) for a in [0,15]]
        rows.append([k,f'{match[k]:,}',f'{DRUMS[k][3]:.2f}',initial(g),sequence(g),initial(h15),sequence(h15)])
    b.table(134,[69,74,72,85,75,82,79],['Drum','IDs','Gap mm','0° first','0° both','15° first','15° both'],rows,bold=(0,1,2),height=22,sz=10)
    b.para(351,'The three highlighted designs take priority in assignments. The remaining five handle additional eligible profiles. Each setting uses the same sidewalls, with the gap between covers adjusted to match each drum. Registry masses are estimated from outer dimensions.',390,10.4)
    b.heading(416,'Tilting the whole fixture along the shaft')
    e=cs['tilt_both']
    b.para(436,f"Among 256 matched starts, tilting gained {e['gained']} two-clean outcomes and lost {e['lost']}. The net difference was {100*e['mean']:+.1f} percentage points. The 95% paired bootstrap interval was {100*e['lo']:+.1f} to {100*e['hi']:+.1f} points. Resampling kept the four starts of each shape together within each drum.",479,10.55)
    b.heading(504,'Cross-check with published product dimensions and masses')
    outside=d['outside']
    rows=[]
    for desc,ok in [('Geometric match',True),('Outside the window',False)]:
        seq=outside.subset(eligible=ok);r=metrics(seq)
        rows.append([desc,len(seq)//3,len(seq),r['clean'],r['stalls'],r['multiple'],r['flags']])
    b.table(517,[146,61,64,60,63,75,67],['75 examples','Profiles','Starts','Clean','Stalls','Multiple','Flags'],rows,height=21,sz=9.8)
    b.para(598,'Three fresh starts each used a direct chute and level shaft. The 52 Japanese label examples and 23 measured supplement profiles span different forms and sizes. Cases outside the window were deliberately assigned to the nearest of the eight drums as a stress test.',640,10.3)
    b.callout(657,78,'Keep the two denominators separate.',
       'The library measures how many IDs match a geometry. The motion test gives eight shapes per drum the same weight. Multiplying the two percentages would not give a reliable estimate of real product coverage.',True)
def examples(b,d):
    b.start('Named examples','How few drums fit the eight examples?',
        'Six drums suffice for static fit under the two tested postures and clearance rules. Five requires relaxing the rules. The counts below show how often both turns were clean in eight starts per example.')
    target=d['targets']
    keys=['far10','far5','zetia','zoloft','adderall','d3','multi','oil']
    a=['B','R','N','N','B','N','VIT','GEL']
    c=['U058','R71','U008','U036','R90','A083','VIT','GEL']
    mm={r['menu']:r for r in menus(d)}
    rows=[]
    for p,n,k,j in zip(keys,NAMES,a,c):
        m=target.subset(pill=p,drum=k,tilt=0)
        t=target.subset(pill=p,drum=k,tilt=15)
        z=target.subset(pill=p,drum=j,tilt=0)
        assert len(m)==len(t)==len(z)==8
        rows.append([n,sequence(m),sequence(t),mm['six_a'][p],mm['six_b'][p],sequence(z)])
    rows.append(['Both clean / 64',*[mm[s]['both'] for s in ['five','five15','six_a','six_b','eight']]])
    b.table(133,[139,77,70,79,79,92],['Example','5 level','5 at 15°','6A level','6B level','8 level'],rows,bold=(8,),height=20,sz=10)
    b.para(354,'Both six-drum sets share one slot for the Zoloft and D3 models. Set A pairs the 9 mm round with the diamond. Set B pairs the two rounds. The other four keep their individual pockets. The five-drum set shared a slot that double-fed the small oval. Identical controls reuse their trials.',399,10.35)
    b.heading(423,'Do the two round cases keep working for five commands?')
    r=d['repeat']
    rows=[]
    for k in ['R71','R90']:
        seq=r.subset(drum=k);scores=metrics(seq)
        rows.append([k,initial(seq),sequence(seq),scores['five'],scores['all_commands'],scores['all_clean'],scores['all_multiple']])
    b.table(435,[76,69,78,72,85,74,82],['Drum','First','First two','All five','Attempts','Clean','Multiple'],rows,height=22,sz=10)
    b.para(520,'Eight new 30-piece starts per round model, with the same 5.10 mm guide pair. A stall or timeout stops the sequence. The first three counts are per starting pile. The last three count attempted commands.',559,10.35)
    b.heading(585,'The long softgel needs its own check')
    a,c=[r.subset(pill='oil',chute=name) for name in ['shelf','direct']]
    b.para(606,f'The level GEL drum with 25 × 8.5 mm rigid fish oil models had two clean commands in {sequence(a)}/8 stepped-chute starts and {sequence(c)}/8 direct-chute starts. The same starting piles were reused. A filled softgel can deform or stick, and coating behavior was not measured.',647,10.4)
    b.callout(664,72,'The multivitamin is a proxy.',
        'GNC Mega Men was identified as a caplet, but its three dimensions were not verified. The 19 × 8 × 6 mm example represents an assumed large multivitamin. The 9 mm round model also has an assumed thickness.',True)

def family(b,d):
    b.start('Smallest useful set','Can one pocket serve several round sizes?',
        'The motion test favored U028 and U051 for repeated delivery on their assigned groups. I checked them on new profiles and tried sharing the larger pocket across four round examples.')
    b.heading(143,'Four round sizes on a single drum')
    ss=list(sharing(d));rows=[]
    for i in range(0,len(ss),4):
        a=ss[i:i+4]
        rows.append([a[0]['drum'],f"{a[0]['gap_mm']:.2f}",*[r['three'] for r in a],
                     sum(r['three'] for r in a),sum(r['all_multiple'] for r in a)])
    b.table(155,[72,69,68,61,61,61,69,75],['Drum','Gap mm','7.1 mm','8.0 mm','8.6 mm','9.0 mm','Total /32','Multiple'],rows,height=22)
    b.para(286,'Each diameter column counts three clean commands in succession out of eight matched, 30-piece fills. The four thicknesses were 3.2, 3.8, 3.7, and 3.6 mm. The last column counts commands with multiple exits. The 9.0 mm R90 control at 5.10 mm reuses the first three turns of the five-command trial.',323,10.3)
    b.heading(350,'Fresh check of the two most promising upright designs')
    stats=list(shortstats(d))
    rows=[[r[k] for k in ('drum','profiles','nominal_both','fine_both','both_steps','still_both','offset_both')] for r in stats]
    b.table(363,[71,63,85,75,82,80,80],['Drum','Shapes','0.25 ms','0.125 ms','Pass both','No shake','+0.4 mm'],rows,bold=(2,),height=22,sz=10)
    r=stats[-1]
    b.para(471,'Each shape had one new 16-piece pile. A pass requires two clean commands. The two time steps use the same starting poses. “Pass both” counts profiles passing at both steps. The last two columns separately remove shaking or shift the drum toward the rear at the original 0.25 ms step.',512,10.35)
    b.para(535,f"The pair fits 5,261 of 24,091 registry IDs by geometry (21.8%). Of the 48 new profiles, 45 were round. Changing only the numerical time step changed the two-turn verdict for {r['changed']}. This limits confidence in individual predictions.",577,10.55)
    b.heading(606,'What changes on the machine?')
    b.para(626,'The two assemblies share 13 of 16 solids. The drum and two tapered guide plates change together. The guide gaps are 5.10 and 6.10 mm. At maximum nominal end play, the guide edge can extend 0.10 or 0.125 mm over the pocket, even when the solids clear each other.',661,10.45)
    b.callout(676,64,'Start with alignment.', 'Center the drum on its shaft before testing. Measure end play and check the opening at both extremes. A geometric match alone cannot rule out a jam or an extra exit.')
def longforms(b,d):
    b.start('Shape families','Where the longer shapes still jam',
        'Tablets dominate the registry. Enlarging a set to maximize product count can leave softgels almost entirely uncovered. I also searched for the best single fixed pocket by fit within each capsule family.')
    b.heading(141,'Static matches by dosage form')
    pop=list(populations())
    rows=[]
    for group,label in [('tablet','Tablet'),('hard_capsule','Hard capsule'),('softgel','Softgel'),('capsule','Unspecified capsule'),('round','Round outline')]:
        a=[r for r in pop if r['value']==group]
        rows.append([label,f"{a[0]['screened']:,}",*[f"{r['fits']:,}" for r in a]])
    b.table(154,[144,73,69,69,75,106],['Category','IDs','Pair','Core 3','Best 8','Pair + 2 long'],rows,bold=(2,),height=21,sz=10)
    b.para(300,'The round row overlaps the form categories. The last column adds A150 and A222 to the tablet pair. A150 matched the most hard capsules (1,844 of 3,353). A222 matched the most softgels (365 of 1,600). Their guide gaps are 20.25 and 26.90 mm.',339,10.5)
    b.heading(365,'Motion with the level shaft and two chute styles')
    cases=list(form_results(d))
    rows=[]
    for i in range(0,8,2):
        a,z=cases[i:i+2]
        rows.append([a['form'],a['drum'],a['commands'],a['clean'],z['clean'],a['both'],z['both']])
    b.table(378,[108,53,52,80,82,80,81],['Group','Drum','Starts','Direct 1','Step 1','Direct both','Step both'],rows,height=23,sz=9.8)
    b.para(515,'The first two groups each use 12 previously untested shapes with two 16-piece fills per shape. The fish oil rows compare the same eight larger starting piles on two pockets. “1” counts a clean first turn. “Both” requires two consecutive clean turns. Step denotes the chute with the projecting shelf.',559,10.35)
    b.para(585,'The A222 pocket is 26.30 mm along the shaft, 9.60 mm across, and 9.20 mm deep. Its size accepts many long models once aligned. Neither a geometric match nor a successful initial turn establishes consistent loading from a pile.',627,10.5)
    b.callout(653,82,'Separate the capsule decision from the tablet decision.',
        'Use a dedicated feed test for long shapes. The study treats both capsules and softgels as rigid. Actual surface tack, seams, material flexibility, and the contact pressure that causes damage all remain unknown.',True)
def incident(b,d):
    b.start('Failure analysis','Two thin tablets fit in one deep slot',
        'A pilot pocket shared by two small oblong shapes carried a stacked pair through the outlet. This occurred outside the selected eight-drum set. It illustrates why a larger opening may make delivery worse.')
    show(b,'incident/stacked_pair*.png',132,295)
    b.heading(454,'Why it happened')
    b.para(474,'The shared pocket was 4.95 mm deep. Another 0.50 mm separated the drum and housing. Two 2.60 mm tablets need 5.20 mm, leaving 0.25 mm at the centerline. A separate check of the curved housing also found a centered stack with positive clearance at every vertex.',515,10.6)
    b.heading(540,'How certain is this event?')
    b.para(561,'Both pieces passed through the actual outlet, 12 milliseconds apart, with no pinch flag. Reducing the time step by half or three quarters after seating preserved both exits. Refining from shutter release changed the outcome to a stall in both replays. The exact event depends on the loading simulation.',602,10.6)
    h=d['holdout'];n=sum(int(x['drops'])>1 for x in h.rows)
    b.callout(636,95,'A contact warning alone cannot verify the count.',
        f"The eight selected drums produced {n} multiple exits in {len(h.rows)} attempted commands on the 64 evaluation profiles. Stalls and empty cycles were common. Some piles never reached a second turn. Treat the stack as a demonstrated mechanism, with its real frequency unknown.",True)
def limits(b,d,cs):
    n=sum(len(t.rows) for t in d.values())
    count=len(set.union(*(t.envelopes for t in d.values())))
    b.start('Reliability','Which conclusions are stable?',
        f'The study recorded {n:,} attempted commands across {count} distinct combinations of proxy shape and dimensions. Many commands reuse one pile or geometry. Diagnostic replays are excluded.')
    b.heading(144,'Change one setting on a matched first command')
    rows=[]
    for label,k in [('Use the stepped chute','shelf'),('Halve the time step','fine'),('Lower friction to 0.18','mu18'),('Raise friction to 0.46','mu46'),('Shift drum +0.40 mm at 15°','end')]:
        q=cs[k]
        rows.append([label,q['n'],q['before'],q['after'],q['lost'],q['gained']])
    b.table(156,[201,58,68,69,67,73],['Change','Starts','Before','After','Lost','Gained'],rows,height=21,sz=10.1)
    b.para(304,'Before and after count clean commands. Lost and gained distinguish changes hidden in the total. The baseline uses a direct chute, centered drum, friction coefficient 0.30, and 0.25 ms step. The first four comparisons use a level shaft. Each comparison starts with identical packed poses.',343,10.4)
    b.heading(370,'Where the model can mislead')
    h=d['holdout']
    q=np.quantile([float(r['rotor_overlap_mm']) for r in h.rows],.95)
    b.para(392,f"Among 856 evaluation commands, the 95th percentile of peak simulated rotor overlap was {q:.2f} mm. That is comparable to some proposed clearances. Pinch flags signal opposing loads of at least 0.5 newton each for 10 ms. Rigid models cannot predict cracks, dents, or leaking softgels.",433,10.55)
    b.para(463,'The reservoir held up to 30 pieces. The fixture tilted as a unit at release. Shaking at 18 Hz was imposed in software. Neither a full retail bottle nor a motor or shaker mounted on a printed unit was modeled. Friction, actual acceleration, surface tack, and print variations remain uncalibrated.',505,10.55)
    b.heading(531,'What the inputs represent')
    b.para(553,'The Korean export supplies shape, form, and three dimensions for 24,091 retained IDs. These yield 12,505 distinct convex models. Additional Japanese labels and published supplement measurements supply whole-piece masses for a separate panel. See the linked evidence and input tables in the study folder.',594,10.55)
    b.callout(627,105,'Smallest useful bench check',
        'Use inert blanks only. Start with the level U028 and film the throat and outlet. Record empty turns, multiple exits, stops, and visible marking separately. Measure slip angle, blank dimensions, and actual vibration. Calibrate with some fills and reserve fresh fills for testing. Do not use the mechanism for unattended dosing.',True)

if __name__=='__main__':
    d=validate()
    cs={r['metric']:r for r in contrasts(d)}
    b=Brief()
    lead(b,d,cs)
    inventory(b)
    evaluation(b,d,cs)
    examples(b,d)
    family(b,d)
    longforms(b,d)
    incident(b,d)
    limits(b,d,cs)
    b.save()

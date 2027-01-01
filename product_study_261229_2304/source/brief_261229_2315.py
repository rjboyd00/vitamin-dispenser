"""Illustrated brief for the archived experiment. Narrative sections refer to these exact runs."""
from assess_261229_2310 import Study,ROOT,datetime,choose,collect,clean,MODES,refine,write,flagged,result
from profiles_261229_2304 import model,vertices,DATA
from pathlib import Path
from scipy.spatial import ConvexHull
import json,re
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
        self.dest=ROOT/datetime.now().strftime('swap_study_%y%m%d_%H%M.pdf')
        if self.dest.exists():raise FileExistsError(self.dest)
        self.pdf=Canvas(str(self.dest),pagesize=(612,792))
        self.pdf.setAuthor('Open vitamin dispenser study')
        self.pdf.setTitle('One frame, interchangeable feed parts')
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

NAMES=['Farxiga 10 mg','Farxiga 5 mg','Zetia 10 mg','Zoloft 50 mg','Adderall 10 mg','Vitamin D3','Multivitamin proxy','Fish oil']
SHORT={'common':'Common','rotor':'A','guided':'A + guides','bare':'B','edge':'B + guides'}
def count(turns):
    return sum(clean(t[0]) for t in turns),sum(len(t)==2 and all(map(clean,t)) for t in turns)

def comparison(b,studies,merged):
    b.start('Matched fills','Which parts make a difference?',
        'Each cell shows clean first turns  /  fills with two clean turns in a row, out of 12. A clean turn finished with exactly one exit and no sustained pinch warning. A stop ends the sequence.')
    rows=[]
    for p,name in zip(DATA,NAMES):
        values=[count(merged[p,v].values()) for v in MODES]
        rows.append([name]+[f'{a}  /  {d}' for a,d in values])
    b.table(137,[132,80,68,95,66,95],['Rigid model']+list(SHORT.values()),rows,bold=(1,4),height=24,sz=10.3)
    b.para(373,'A is a fitted shallow pocket. B holds discs and diamonds upright, turns caplets onto their side, or gives softgels more room. Each guided version adds two tapered covers to the same drum. The common pocket is 26.5 × 10 × 9.25 mm. All five designs use the same housing and loading motion.',414,10.3)
    b.heading(437,'What happened on the first command?')
    totals=[]
    for mode in [*MODES,'selected']:
        trials=[t for p in DATA for t in merged[p,choose()[p] if mode=='selected' else mode].values()]
        first=[t[0] for t in trials]
        a,d=count(trials)
        totals.append([SHORT.get(mode,'Screen picks'),a,d,sum(r['status']=='stall' for r in first),
            sum(r['status']=='timeout' for r in first),sum(result(r)==('complete',0) for r in first),
            sum(int(r['drops'])>1 for r in first),sum(map(flagged,first))])
    assert totals[-1][1:]==[43,29,36,2,12,0,43] and totals[0][1:3]==[8,5]
    b.table(451,[104,59,60,52,63,57,70,71],['96 fills each','Clean','Both','Stall','Timeout','Empty','Multiple','Pinch flag'],totals,bold=(5,),height=21,sz=9.6)
    b.para(616,'The last row uses one choice per shape from a separate ten-fill screen, before comparing the 12 new fills. “Both” counts two clean turns. Pinch warnings can coincide with other outcomes. All eight profiles have equal weight. These are repeated comparisons on the same piles.',652,10.15)
    b.callout(667,70,'The next design problem is feeding a single piece.',
        'The diamond, Zetia, and multivitamin models never achieved two clean turns in succession in this comparison. Increasing pocket volume alone could allow a second piece to enter.',True)

def silhouette(b,key,x,y,k,fill,dim=0):
    pts=vertices(model(key,'rotor'))[:,[2,dim]]
    points=pts[ConvexHull(pts).vertices]
    path=b.pdf.beginPath()
    for j,(u,v) in enumerate(points):
        (path.lineTo if j else path.moveTo)(x+u*k,792-y+v*k)
    path.close()
    b.pdf.setFillColor(HexColor(fill))
    b.pdf.drawPath(path,fill=1,stroke=0)

def profiles(b):
    b.start('Geometry','Eight shapes, all at the same scale',
        'The silhouettes show the convex collision models from above and from the side. Dimensions are length × width × thickness in millimeters. Choose parts by measured geometry and surface behavior.')
    links=[re.findall(r'\]\((https[^)]+)\)',line) for line in next(ROOT.glob('sources_*.md')).read_text().splitlines() if line.startswith('| ') and 'https' in line]
    assert len(links)==8
    notes=['Diamond • Japanese dimensions','Round • Japanese dimensions','Oval • cross-market estimate','Caplet • thickness assumed','Round • thickness assumed','Softgel • midpoint dimensions','Caplet • no GNC dimensions','Softgel • midpoint width']
    b.box(38,135,536,24,navy)
    for x,name in zip([45,175,270,354,470],['MODEL / LABEL LINK','TOP','SIDE','MODEL SIZE','SOURCE LINKS']):
        b.text(x,151,name,8.4,'B',white)
    for i,(p,name,note,urls) in enumerate(zip(DATA,NAMES,notes,links)):
        y=159+i*48
        b.box(38,y,536,48,pale if i%2==0 else white)
        b.text(45,y+19,name,10.3,'B',navy)
        b.text(45,y+34,note.split(' • ')[0],9.1,'A',slate)
        for j,x in enumerate([184,278]):
            silhouette(b,p,x,y+24,3.45,teal if j==0 else slate,j)
        b.text(354,y+19,' × '.join(f'{a:.1f}' for a in DATA[p][2:5]),9.8,'B',ink)
        b.text(354,y+34,note.split(' • ')[1],9.3,'A',slate)
        for j,url in enumerate(urls):
            x=472+j*33
            b.text(x,y+19,'['+str(j+1)+']',9.4,'B',teal)
            b.pdf.linkURL(url,(x-3,792-y-23,x+19,792-y-8),relative=0)
        b.pdf.linkURL(urls[0],(44,792-y-22,144,792-y-8),relative=0)
    b.para(561,'Follow the numbers for product sources in each row. The source notes in the archive separate published dimensions from estimates. Strengths identify examples only. The Adderall model represents the immediate-release tablet. The multivitamin is a generic test shape.',600,10.35)
    b.heading(623,'Two small tablets fit inside the fish oil outline')
    b.box(38,637,536,95,pale)
    silhouette(b,'oil',163,684,8,mint)
    for shift in [-4.15,4.15]:
        silhouette(b,'zetia',163+8*shift,684,8,teal)
    b.para(656,'This is a three-dimensional fit check. Two Zetia models with a 0.2 mm gap clear every face of the fish oil model by at least 1.79 mm. In a separate test, both left the common pocket in a single turn after deliberate placement.',722,10.5,285,273,navy)

def uncertainty(b,studies,merged):
    b.start('Confidence','How much should we trust the model?',
        'Use these results to choose the next mechanism to test. Small differences in the initial pile, contact model, or time step can change which piece reaches the pocket.')
    b.heading(149,'The same 48 starts at two time steps')
    stats=refine(studies,merged)
    sizes=studies['sizes']
    assert sum(x['clean_changed'] for x in stats)==14
    assert sum(x['outcome_changed'] for x in stats)==25
    b.table(164,[128,102,90,88,128],['Screen pick','Parts','0.25 ms','0.125 ms','Clean status changed'],
        [[name,SHORT[r['mode']],str(r['nominal'])+' / 6',str(r['fine'])+' / 6',str(r['clean_changed'])+' / 6'] for name,r in zip(NAMES,stats)],
        height=19,sz=9.7)
    b.para(352,'The clean count moved from 22 to 20. A different stop status or exit count occurred in 25 of 48 pairs, and 14 changed clean classification. The packed poses were held fixed. Only the integration step after shutter release changed. Contacts overlapped by up to 0.625 mm in the 12-fill comparison.',390,10.3)
    b.heading(417,'What if a piece is thicker or wider?')
    rows=[]
    for p,name in list(zip(DATA,NAMES))[2:]:
        row=[name]
        for variant in ['low','high']:
            key=(p+'_'+variant,choose()[p])
            c=sizes.config[key]
            row+=[' × '.join(f'{c[k]:g}' for k in ('length','diameter','thickness')),str(sizes.summary(*key)['first_clean'])+' / 6']
        rows.append(row)
    b.table(432,[124,143,60,149,60],['Inputs','Smaller case in mm','Clean','Larger case in mm','Clean'],rows,height=20,sz=9.6)
    b.para(590,'Each case used six new piles, the original selected parts, nominal mass, and friction of 0.30. The size brackets are engineering tests. The manufacturer gives the ranges used for vitamin D3 and fish oil. Other variants are assumptions. The piles differ between sizes.',627,10.25)
    b.callout(642,93,'Start with inert pieces. Keep actual medication out of this fixture.',
        'Calibrate sliding friction, vibration, and stall torque on the printed fixture before trusting a ranking. Then compare filmed exits and stop angles with the predicted cases. Rigid meshes omit shell flex, tack, surface marks, wear, and breakage. The pinch flag has no measured damage threshold.',True)

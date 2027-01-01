"""Produce the mechanical comparison from the checked, per-attempt tables."""
from digest_261229_1652 import BASE, results, read
from datetime import datetime
import math
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path

navy,teal,muted,orange,red='#153648','#047A6C','#3D5967','#E9A642','#C3523B'
pale,grey,rules='#E0F3EE','#EDF2F3','#D4DFE1'
regular,bold='Helvetica','Helvetica-Bold'
fonts=Path('/System/Library/Fonts/Supplemental')
if (fonts/'Arial.ttf').exists():
    regular,bold='AR','AB'
    for label,name in [(regular,'Arial'),(bold,'Arial Bold')]:
        pdfmetrics.registerFont(TTFont(label,str(fonts/(name+'.ttf'))))

class Report:
    def __init__(self,path):
        if path.exists():raise FileExistsError(path)
        self.c=Canvas(str(path),pagesize=(612,792))
        self.c.setTitle('Bottle-fed drum | Simulation and trial parts')
        self.c.setAuthor('Capsule dispenser design study')
        self.data=results()
        self.options=[('Original paddle','paired','original'),('Side feed + paddle','paired','elbow_arm'),
                      ('Low shelf, still','paired','slant_still'),('Continuous, 80 ms','timing','continuous'),
                      ('Continuous, 560 ms','timing','steady_long'),('Timed, 560 ms','timing','pause_long')]
        self.spec={}
        for tag in ('paired','timing'):
            c,_=read(next((BASE/'results').glob(tag+'_*')))
            self.spec.update({i['name']:i for i in c['configs']})

    def text(self,x,y,t,s=10,b=False,k=navy,align='left'):
        f=bold if b else regular
        t=str(t)
        w=pdfmetrics.stringWidth(t,f,s)
        a={'center':.5,'right':1,'left':0}[align]
        x-=a*w
        assert x>10 and x+w<602 and y<790,(x,y,t)
        self.c.setFont(f,s)
        self.c.setFillColor(HexColor(k))
        self.c.drawString(x,792-y,t)

    def para(self,x,y,t,w=534,s=10.5,line=14,end=None):
        for txt in simpleSplit(t,regular,s,w):
            self.text(x,y,txt,s,k=muted)
            y+=line
        if end:assert y-line<=end,(t,y-line,end)
        return y

    def rect(self,x,y,w,h,k,r=0):
        self.c.setFillColor(HexColor(k))
        self.c.roundRect(x,792-y-h,w,h,r,stroke=0,fill=1)

    def top(self,no,slug,title):
        self.text(38,36,'SINGLE-POCKET DRUM     /     '+slug,9,True,teal)
        self.text(574,36,'SIMULATION     /     BUILD 02',9,True,muted,'right')
        self.text(37,73,title,25.5,True)
        self.rect(38,747,536,1,rules)
        self.text(38,768,'MECHANICAL PROTOTYPE    /    INERT TEST PIECES ONLY',8.5,True,muted)
        self.text(574,768,f'0{no}   /   03',9,True,teal,'right')

    def grid(self,top,labels,widths,rows,highlight=-1,height=23):
        left=38
        assert sum(widths)==536
        for i,row in enumerate([labels]+rows):
            y=top+i*height
            self.rect(left,y,536,height,navy if i==0 else pale if i-1==highlight else grey if i%2 else '#FAFCFC')
            x=left
            for j,(text,width) in enumerate(zip(row,widths)):
                letter=9 if not i else 9.8
                assert pdfmetrics.stringWidth(str(text),bold,letter)<width-3,(text,width)
                self.text(x+8 if not j else x+width/2,y+.5*height+3.5,text,letter,(i==0 or j==0 or i-1==highlight),
                          '#FFFFFF' if i==0 else teal if i-1==highlight else navy,'left' if not j else 'center')
                x+=width

    def overview(self):
        self.top(1,'FULL-BOTTLE TRIALS','The shelf helped. Timing mattered more.')
        self.para(38,98,'The sloped shelf with timed vibration completed one drop on 28 of 40 first turns. Only 9 of 40 fills delivered five singles in succession. Use the model to choose a bench experiment. It is not ready for daily dispensing.',end=130)
        self.text(38,154,'First turn after opening the bottle',15,True)
        self.text(574,154,'40 shared starting piles per design',9.5,False,muted,'right')
        for x,col,t in [(39,teal,'Single'),(114,orange,'Empty'),(185,red,'Stall')]:
            self.rect(x,168,10,10,col,2)
            self.text(x+15,177,t,9.5,True)
        for x,t in zip([402,451,497,553],['Single','Empty','Stall','Pinch*']):
            self.text(x,177,t,9,True,muted,'center')
        for i,(label,exp,key) in enumerate(self.options):
            r=self.data[exp][key,'first']
            y=194+i*26
            if i==5:self.rect(35,y-5,542,25,pale,4)
            self.text(39,y+10,label,10,True,teal if i==5 else navy)
            x=163
            vals=[r['one_completed'],r['empty_completed'],r['stall']]
            assert sum(vals)==40
            for n,col in zip(vals,[teal,orange,red]):
                self.rect(x,y,5.22*n,13,col)
                x+=5.22*n
            for x,n in zip([402,451,497,553],vals+[r['flag_050']]):
                self.text(x,y+10,n,10,True,navy,'center')
        self.para(38,362,'* A pinch flag means sustained opposing loads on one capsule. It can overlap any outcome. We counted a stalled turn as a stall even if a capsule exited first. No double exits occurred with the long capsule.',s=9.7,line=13,end=391)
        self.text(38,418,'What happened over five requested turns',15,True)
        rows=[]
        for label,exp,key in self.options:
            r=self.data[exp][key,'all']
            rows.append([label,r['attempts'],r['one_completed'],r['empty_completed'],r['stall'],r['flag_050'],r['fills_with_two_empty_in_row'],r['fills_all_one']])
        self.grid(431,['Setup','Turns','Single','Empty','Stall','Pinch*','Dry fills','5 of 5'],[137,57,57,57,52,52,66,58],rows,5)
        self.para(38,610,'Each fill started with 17–21 loose capsules measuring 23.4 × 8.56 mm. Runs ended at the first stall. Turns therefore have different denominators. Dry fills had at least two consecutive completed empty turns while stock remained. The last column counts fills with five completed singles.',s=10.1,line=13.3,end=661)
        self.rect(38,670,536,63,'#FFF0DB',7)
        self.text(50,691,'A stalled motor does not tell you how many capsules came out.',11.3,True,'#914322')
        self.para(50,708,'Two original runs stalled after an exit. A blind retry could dispense another capsule. Count at the outlet and stop on an uncertain reading.',510,10.1,13,end=730)
        self.c.showPage()

    def cross(self,cx,cy,c):
        k=2.04
        def pos(x,z):return cx+x*k,792-cy+z*k
        def polygon(pts,color):
            p=self.c.beginPath()
            p.moveTo(*pos(*pts[0]))
            for pt in pts[1:]:p.lineTo(*pos(*pt))
            p.close()
            self.c.setFillColor(HexColor(color))
            self.c.drawPath(p,fill=1,stroke=0)
        def circle(x,z,r,col):
            self.c.setFillColor(HexColor(col));self.c.circle(*pos(x,z),r*k,fill=1,stroke=0)
        self.rect(cx-83,cy-126,166,192,grey,8)
        for a,label in [(-1,'left'),(1,'right')]:
            polygon([*c[label],(a*31,52),(a*31,-28),(a*7,-28),(a*7,-12),(c[label][0][0],-12)],'#829BA7')
            polygon([(a*14,52),(a*31,52),(a*31,56),(a*14,56)],navy)
        circle(0,0,22.5,grey);circle(0,0,22,teal);circle(0,0,5.5,navy)
        r=c['r']; z=c['seat']+r; f=c['flare_z']; w=r+c['flare']
        circle(0,z,r,grey)
        polygon([(-r,z),(-r,f),(-w,23),(w,23),(r,f),(r,z)],grey)
        if c['paddle']:polygon(c['paddle'],orange)
        for a in (-1,1):
            for z in (-17,17,37):circle(26*a,z,1.8,navy)

    def parts(self):
        self.top(2,'FUNNEL AND DRUM','Route capsules in from the side')
        self.para(38,99,'The original throat can admit a capsule end first. The new shelf blocks the straight drop, leaving room for a capsule to roll under the lip. A capsule can also bridge the side passage and leave the drum empty.',end=135)
        for x,name,key in [(121,'Original','original'),(306,'Side feed + paddle','elbow_arm'),(491,'Low shelf','pause_long')]:
            self.cross(x,268,self.spec[key])
            self.text(x,353,name,11.5,True,navy,'center')
        self.para(38,374,'Front sections at the loading position. Teal shows the rotating drum, gray shows the frame, and orange shows the paddle. The shaft runs into the page. The timed version uses the low shelf without a paddle.',s=9.8,line=13,end=402)
        self.text(38,426,'How the strongest candidate loads',15,True)
        self.para(38,446,'The 44 mm drum starts 65° before the inlet. A sloped ledge reaches 6 mm beyond the centerline. Its underside rises from 31.5 to 35 mm above the shaft. The groove is 9.92 mm wide at the rounded seat and extends across the full 24.6 mm drum.',s=10.4,line=14,end=487)
        self.para(38,500,'At the inlet, hold for 560 milliseconds. Shake for about 380 milliseconds, ramp down over 70, then let the capsule settle. Turn to the outlet, pause for 130 milliseconds, and restart vibration on the return. The simulation assumes an external shaker. The printed parts cannot produce this motion alone.',s=10.4,line=14,end=546)
        self.text(38,572,'Why the pocket needs to match the pill',15,True)
        spec=[('11 × 7.8 capsule, original','short'),('Same capsule, short cup','shortcup'),('11.2 × 6.5 round tablet','coin'),('18 × 10 × 7 oval','oval')]
        rows=[]
        for label,key in spec:
            r=self.data['variety'][key,'first']
            rows.append([label,r['one_completed'],r['empty_completed'],r['stall']+r['timeout'],r['multi_any'],r['flag_050']])
        self.grid(583,['First turns, 8 per case','Single','Empty','Stop','Double','Pinch*'],[208,62,62,64,70,70],rows,1,20)
        self.para(38,701,'The short cup has a 12.5 mm blind pocket. It eliminated observed doubles in this small screen, but 5 of 8 attempts still flagged a pinch. The round tablet had three stalls and one timeout. These are illustrative shapes.',s=9.8,line=13,end=736)
        self.c.showPage()

    def limits(self):
        self.top(3,'EVIDENCE AND LIMITS','What the simulation actually measured')
        def block(y,h,txt,end):
            self.text(38,y,h,13,True,teal)
            self.para(38,y+19,txt,s=10.3,line=13.6,end=end)
        block(107,'A fresh pile for every paired start','MuJoCo 4.2.0 simulated rigid bodies in three dimensions under gravity. Randomly oriented capsules settled above a temporary shutter. Pieces protruding above the 108 mm fill limit were excluded. The shutter opened, and a 480 millisecond settling period preceded the first turn. The same 40 starts, numbered 301–340, were used across all six setups.',180)
        block(204,'Assumptions that affect the results','The example bottle has a 40 mm inside diameter and a 28 mm neck. The long capsule weighs 0.8 g in the model. The assumed sliding friction coefficient is 0.30, the target speed is 4.2 radians per second, and the torque limit is 12 millinewton meters. The shaker applies vertical and axial accelerations a quarter cycle apart, each peaking at 1.9 times gravity at 18 hertz.',276)
        block(299,'Stalls, outlet crossings, and alignment','A stall needs less than 2° of progress in 200 milliseconds with at least 90% of the forward torque limit for 90% of that window. An outlet event counts a unique center below 32 mm beneath the shaft. The low shelf with timed shaking placed a capsule within 6° of the shaft and at most 19 mm above it on 28 of 40 first turns, versus 16 for the original. This is a loading indicator.',373)
        block(394,'Pinch flags are a mechanical warning','The same pill must experience opposing normal loads at least 0.5 newtons each for 10 consecutive milliseconds. One side must be a moving part. The directions must differ by more than 120°. At 0.25, 0.5, and 1.0 newtons, the timed design flagged 14, 13, and 0 of 158 turns. Shell deformation, breakage, and actual material strength were not modeled.',467)
        self.text(38,492,'Sensitivity of the timed design',13,True,teal)
        labels=[('Reference','nominal'),('Friction 0.15','friction15'),('Friction 0.45','friction45'),('Half time step','half_time_step'),('Half torque','torque6'),('Double torque','torque24')]
        rows=[]
        for label,key in labels:
            r=self.data['tolerance'][key,'first']
            rows.append([label,r['one_completed'],r['empty_completed'],r['stall'],r['timeout'],r['flag_050']])
        self.grid(504,['Same 20 first turns','Single','Empty','Stall','Timeout','Pinch*'],[171,72,72,66,82,73],rows,0,19)
        self.para(38,655,'The reference step was 0.50 milliseconds. Halving it changed first-turn singles from 15 to 17. The largest numerical contact overlap in the timed runs was 0.475 mm. Curved boundaries are faceted, and the simulation omits printing errors, stickiness, dust, and wear.',s=10.1,line=13,end=698)
        self.para(38,710,'Next bench check: use a clear cover and inert dummies. Record whether the pocket is filled before rotation and confirm every exit independently. Do not use the prototype to dispense anything for consumption.'.replace('Next bench check: use','For the next bench check, use'),s=10.1,line=13,end=738)
        self.c.showPage()

if __name__=='__main__':
    path=BASE/datetime.now().strftime('bottle_feed_study_%y%m%d_%H%M.pdf')
    g=Report(path)
    g.overview()
    g.parts()
    g.limits()
    g.c.save()
    print(path)

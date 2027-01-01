"""True-scale sections of the rail meshes and paired one-capsule launch counts."""
from pathlib import Path
from datetime import datetime
import csv, sys, subprocess
from collections import Counter, defaultdict
from dataclasses import replace
import numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parents[1]/'source'))
from profiles_261231_1446 import SAWS, Saw, shape, RUN, SUBSET, records, PROFILES
for key,mac,linux in [('regular','Arial','DejaVuSans'),('bold','Arial Bold','DejaVuSans-Bold')]:
    fn=Path('/System/Library/Fonts/Supplemental')/(mac+'.ttf')
    if not fn.exists():fn=Path('/usr/share/fonts/truetype/dejavu')/(linux+'.ttf')
    pdfmetrics.registerFont(TTFont(key,str(fn)))
ink='#102F42';text='#28495B';muted='#496775';pale='#E8EFF1';white='#FFFFFF'
teal='#00776E';green='#D2EFEB';rust='#B44217';apricot='#FDE2CE';grey='#79909D'
def countpairs():
    data=records('shapes')
    tags={p['signature'] for p in SUBSET}
    assert len(tags)==12 and len(data)==len(SAWS)*len(tags)
    ix=defaultdict(dict)
    for r in data:
        assert r['stock']=='1' and r['turn']=='1' and float(r['us'])==25 and r['case']=='low23_quiet'
        assert float(r['initial_mm'])==0
        assert r['signature'] not in ix[r['design']]
        ix[r['design']][r['signature']]=r
    assert len(ix)==len(SAWS) and all(set(t)==tags for t in ix.values())
    counts=defaultdict(Counter)
    out=[]
    for name,s in SAWS.items():
        if s.profile!='saw':continue
        alt=replace(s,profile='reverse')
        assert SAWS[alt.tag]==alt
        a,b=ix[name],ix[alt.tag]
        m=Counter()
        for key in tags:
            ra,rb=a[key],b[key]
            assert all(ra[k]==rb[k] for k in ['seed','pill','stock','signature','us','case'])
            u,v=int(ra['clean']),int(rb['clean'])
            m.update(dict(pairs=1,original=u,reverse=v,gained=int(v>u),lost=int(v<u),both=u*v,neither=(1-u)*(1-v)))
        m['better']=int(m['reverse']>m['original'])
        m['worse']=int(m['reverse']<m['original'])
        m['same']=1-m['better']-m['worse']
        counts['all']+=m;counts[s.n]+=m
        if s.height in (2.7,4.5,6.) and s==Saw(n=s.n,height=s.height):
            counts['balanced']+=m
        out.append(dict(original_id=name,reverse_id=alt.tag,teeth=s.n,relief=s.height,pitch=RUN/s.n,**m))
    assert len(out)==159 and counts['all']['pairs']==1908 and counts['balanced']['pairs']==216
    return counts,out
def section(s,group=1):
    assert SAWS[s.tag]==s
    blocks=[np.array(o['vertices']) for o in shape(s.tag,'H24') if o['move']==group and o['role']=='capped_v']
    return [v[v[:,2]>4.200001] for v in blocks]
def profile(s):
    pts=[]
    for block in section(s):
        top=block[np.isclose(abs(block[:,0]),s.gap/2),1:]
        assert np.all(np.diff(top[:,0])>0)
        pts.extend(top)
    pts=np.array(pts)
    assert np.isclose(pts[-1,0]-pts[0,0],RUN)
    return pts-[pts[0,0],21.48]
W,H=1100,1365
class Sheet:
    def __init__(self,path):
        self.c=Canvas(str(path),pagesize=(W*.6,H*.6));self.c.scale(.6,.6)
        self.c.setTitle('Inclined staircase | Tooth geometry and matched reversals')
        self.c.setAuthor('Open dispenser study')
    def rect(self,x,y,w,h,fill):
        self.c.setFillColor(HexColor(fill));self.c.rect(x,H-y-h,w,h,fill=1,stroke=0)
    def t(self,x,y,msg,size=18,bold=False,color=ink,align='l',limit=None):
        font='bold' if bold else 'regular'
        width=pdfmetrics.stringWidth(msg,font,size)
        if limit:assert width<limit,(msg,width,limit)
        self.c.setFillColor(HexColor(color));self.c.setFont(font,size)
        {'l':self.c.drawString,'m':self.c.drawCentredString,'r':self.c.drawRightString}[align](x,H-y,msg)
    def line(self,points,color,width=1,dash=False,fill=None):
        p=self.c.beginPath();p.moveTo(points[0][0],H-points[0][1])
        for x,y in points[1:]:p.lineTo(x,H-y)
        if fill:p.close();self.c.setFillColor(HexColor(fill))
        self.c.setStrokeColor(HexColor(color));self.c.setLineWidth(width);self.c.setLineJoin(1)
        self.c.setDash([6,5] if dash else [])
        self.c.drawPath(p,stroke=int(width>0),fill=int(bool(fill)))
    def section(self,s,x,y,k,depth,bright,light,one=False):
        a=profile(s)
        if one:a=a[:len(PROFILES[s.profile])]
        pts=[[x+u*k,y-z*k] for u,z in a]
        self.line([*pts,(pts[-1][0],y+depth),(x,y+depth)],light,0,fill=light)
        self.line([(x,y),(pts[-1][0],y-6*k/(s.n if one else 1))],grey,1.5,True)
        self.line(pts,bright,3.7)
    def geometry(self):
        self.rect(0,0,W,108,ink)
        self.t(39,33,'OPEN DISPENSER     /     INCLINED STAIRCASE',16,True,'#95DAD6')
        self.t(1060,33,'GEOMETRY STUDY     /     31 DEC 2026',16,True,'#CBE2E9','r')
        self.t(38,82,'What changes when the teeth reverse?',41,True,white)
        self.t(39,145,'The same rail, viewed from the side',26,True)
        self.t(810,144,'Toward the drum',18,True)
        self.line([(973,137),(1059,137)],ink,2.6)
        self.line([(1048,131),(1059,137),(1048,143)],ink,2.6)
        self.t(39,176,'All eight sections use the same scale. The dashed line rises 6 mm over 45.425 mm. Tooth relief is 4.5 mm.',18,False,muted,limit=1020)
        self.t(39,214,'PITCH',15,True,muted)
        self.t(196,214,'ORIGINAL    /    Descend, then step up',17,True,teal)
        self.t(651,214,'REVERSED    /    Climb, then drop',17,True,rust)
        for i,n in enumerate([2,3,5,8]):
            y=302+109*i
            self.rect(38,y-76,1024,1,'#DAE3E6')
            self.t(39,y-25,f'{n} teeth',21,True)
            self.t(39,y+2,f'{RUN/n:.3f} mm',17,False,muted)
            self.section(Saw(n,'saw',4.5),196,y,8.65,23,teal,green)
            self.section(Saw(n,'reverse',4.5),651,y,8.65,23,rust,apricot)
        self.t(39,683,'The reversal also raises the last inner edge by 4.5 mm. That changes the handoff into the drum.',18,True,text)
        self.rect(38,704,1024,1.3,'#BDD0D7')
        self.t(39,742,'Five other tooth profiles',24,True)
        self.t(39,768,'One pitch from a three-tooth rail, with the same 4.5 mm relief.',17,False,muted)
        for i,kind in enumerate(['early','tent','late','crown','mesa']):
            x=40+145*i
            self.section(Saw(3,kind,4.5),x,835,8.65,23,teal,green,True)
            self.t(x+65,884,{'early':'Early peak','late':'Late peak'}.get(kind,kind.title()),17,True,text,'m')
        self.rect(768,721,1,170,'#C9D9E0')
        self.t(916,742,'Across the V',22,True,ink,'m')
        self.t(916,768,'Aligned rails at one crest',16,False,muted,'m')
        s=Saw(3,'saw',4.5,frac=0)
        for side in [1,2]:
            v=section(s,side)[0]
            top=v[np.isclose(v[:,1],v[:,1].min())][:,[0,2]]
            co=[[915+13*x,835-(z-top[0,1])*13] for x,z in top]
            self.line([*co,(co[-1][0],855),(co[0][0],855)],green,0,fill=green)
            self.line([*co],teal,3.5)
            self.line([(co[0][0],835),(co[0][0],855)],teal,2.3)
        self.line([(896.8,846),(933.2,846)],ink,1.4)
        self.t(916,883,'2.8 mm center gap',17,True,text,'m')
    def results(self,data):
        a=data['all'];bal=data['balanced']
        self.rect(0,912,W,H-912,'#EDF4F6')
        self.t(39,958,'One capsule, two tooth directions',28,True)
        self.t(39,989,'Each of the 159 settings used the same 12 launches in both directions. Bars count clean exits on the first command.',17,False,text,limit=1028)
        for row,(key,label,col) in enumerate([('original','Original',teal),('reverse','Reversed',rust)]):
            y=1015+row*49
            self.t(39,y+23,label,20,True,col)
            self.rect(165,y,499,29,'#D2E1E6')
            self.rect(165,y,499*a[key]/a['pairs'],29,col)
            self.t(686,y+23,f"{a[key]:,} / {a['pairs']:,}",21,True,col)
            self.t(1058,y+23,f"{100*a[key]/a['pairs']:.1f}%",25,True,col,'r')
        self.t(39,1180-53,f"Reversing gained {a['gained']} clean exits and lost {a['lost']} on matched launches.",21,True,ink)
        self.t(39,1158,f"Across settings, {a['better']} improved, {a['worse']} worsened, and {a['same']} tied. More settings used two, three, or five teeth.",18,False,text,limit=1024)
        self.t(39,1190,f"With equal coverage of all six tooth counts, the original gave {bal['original']}/216 clean exits and the reverse gave {bal['reverse']}/216.",18,False,text,limit=1024)
        self.rect(39,1214,1022,1.2,'#BED1D9')
        self.t(39,1249,'How to read this screen',20,True)
        self.t(39,1278,'A clean exit requires a completed turn, one detected exit, no pending exit, and no sustained opposing-load warning.',17,False,muted,limit=1024)
        self.t(39,1304,'These are repeated simulations of 12 initial poses. They do not measure full-bottle performance or physical reliability.',17,False,muted,limit=1024)
        self.t(39,1337,'SINGLE-CAPSULE SIMULATION    /    25 MICROSECOND STEP    /    UNTESTED ON HARDWARE',15,True,teal)
    def save(self):self.c.save()
def main():
    data,out=countpairs()
    print(data)
    tag=datetime.now().strftime('%y%m%d_%H%M')
    path=HERE/f'tooth_comparison_{tag}.pdf'
    if path.exists():raise FileExistsError(path)
    sh=Sheet(path);sh.geometry();sh.results(data);sh.save()
    with (HERE/f'reversal_pairs_{tag}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0])
        w.writeheader();w.writerows(out)
    subprocess.run(['pdftoppm','-png','-singlefile','-r','192',str(path),str(path.with_suffix(''))],check=True)
    print(path)
if __name__=='__main__':main()

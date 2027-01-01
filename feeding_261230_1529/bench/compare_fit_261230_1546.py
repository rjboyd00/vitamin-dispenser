"""Draw a printable reference from the actual binary STL end faces."""
from pathlib import Path
from datetime import datetime
import json,struct
from collections import defaultdict,Counter
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
P=Path(__file__).resolve().parent
def profile(name):
    b=(P/name).read_bytes()
    n,=struct.unpack_from('<I',b,80)
    tris=struct.iter_unpack('<12fH',b[84:])
    edges=Counter()
    for t in tris:
        if any(abs(t[i])>1e-6 for i in [4,7,10]):continue
        v=[(t[i],t[i+2]) for i in [3,6,9]]
        edges.update(tuple(sorted(pair)) for pair in zip(v,v[1:]+v[:1]))
    adj=defaultdict(list)
    for (a,b),k in edges.items():
        if k==1:adj[a].append(b);adj[b].append(a)
    assert all(len(v)==2 for v in adj.values())
    out=[min(adj)]
    while len(out)<len(adj):
        out.append(next(v for v in adj[out[-1]] if v not in out))
    assert out[0] in adj[out[-1]]
    return out

target=P/datetime.now().strftime('channel_comparison_%y%m%d_%H%M.pdf')
assert not target.exists()
c=Canvas(str(target),pagesize=(612,792))
c.setTitle('Static comparison of flush and raised V channels')
dark='#17374A';teal='#086958'
def label(x,y,s,size=10,bold=True,col=dark,center=False):
    f='Helvetica-Bold' if bold else 'Helvetica'
    width=pdfmetrics.stringWidth(s,f,size)
    if center:x-=width/2
    assert x+width<594,s
    c.setFillColor(HexColor(col));c.setFont(f,size);c.drawString(x,792-y,s)
def para(y,s):
    for i,line in enumerate(simpleSplit(s,'Helvetica',11,537)):label(38,y+14*i,line,11,False)
label(38,32,'OPEN DISPENSER    /    STATIC FIT TEST    /    INERT BLANKS ONLY',9,True,teal)
label(38,66,'Flush or raised channel edges?',24)
para(91,'Choose the pair closest to the diameter of your inert blanks. Print both at 100% scale in millimeters, with the base flat and the channels open on top. Look into the end with the small edge marks on the left.')
for j,(left,right) in enumerate(zip(json.loads((P/'flush_checks_261230_1546.json').read_text()),json.loads((P/'fit_checks_261230_1545.json').read_text()))):
    assert left['channels']==right['channels']
    y=147+j*194
    label(38,y,f"H{22+j*2}    /    {left['marks']} edge mark"+('s' if j else '')+f"    /    {left['nominal_diameter_mm']:.2f} mm reference diameter",13,True,teal)
    for x0,info,title in [(168,left,'Flush lands at rim'),(444,right,'Raised shoulders, 2.4 mm')]:
        label(x0,y+25,title,11,True,dark,True)
        label(x0,y+42,info['file'],9,False,dark,True)
        s=5.72
        base=792-y-132
        x=x0-info['bounds_mm'][0]*s/2
        p=c.beginPath()
        for i,(u,z) in enumerate(profile(info['file'])):
            (p.lineTo if i else p.moveTo)(x+u*s,base+z*s)
        p.close()
        c.setFillColor(HexColor('#DBEAEF'));c.setStrokeColor(HexColor(dark));c.drawPath(p,fill=1,stroke=1)
        for lane,extra in zip(info['channels'],[.3,.8,1.5]):
            u=x+lane['center_x_mm']*s
            label(u,y+67,f"{lane['mouth_mm']:.2f}",10,True,teal,True)
            label(u,y+150,f"+{extra:.2f}",9,False,dark,True)
label(38,525,'Read each section from left to right',13,True,teal)
para(547,'The numbers above each channel are the mouth widths in millimeters. The numbers below show the total added width relative to the reference diameter. Each lane is 36 mm long with 45° banks and a 2.8 mm center slot recessed 2 mm below their lower tips. The views are enlarged.')
label(38,614,'Compare one matched pair',13,True,teal)
para(636,'Measure the printed mouths at both ends and the widest diameter of the blank. Compare seating in the same lane on each block using the same blank, starting angle, release height, and surface finish. Note any rocking, snagging, or resting on a rim. Then tilt each block along the channel and record the angle at first motion and whether it clears the lane. Repeat from the other end.')
label(38,720,'What this cannot establish',13,True,teal)
para(742,'These static coupons omit the moving teeth, bottle, and drum. They test local fit and sliding only. They cannot establish jam frequency, capsule damage, or dosing reliability.')
c.save()
print(target)

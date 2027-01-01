"""Horizontal metering disc. Render the nominal simulator dimensions."""
import json,sys
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'diagrams'))
from agitators_261230_0133 import (Diagram,Section,arc,marker,white,pale,navy,edge,ink,
    muted,teal,rotor,orange,rust,pill,bronze,walls,math)

class Plate(Diagram):
    H=830

def rect(s,x1,x2,y1,y2,col,outline=None):
    s.draw([(x1,y1),(x1,y2),(x2,y2),(x2,y1),(x1,y1)],col,outline,1.7)

def plan(d,c):
    marker(d,22,153,'1','One slot, half a turn to discharge')
    s=Section(d,316,178,580,455,47.4,4.8)
    s.frame()
    r,e=c['radius'],c['ecc']
    s.disc(0,0,r,rotor,teal)
    # One through-slot at Y = -25 relative to spindle. Backing opening shown dashed.
    x,y=c['exit_half']
    s.dash()
    rect(s,-x,x,e-y,e+y,None,white)
    s.dash(False)
    h=c['span']/2
    a=c['r']
    rect(s,-a,a,-e-h,-e+h,white,navy)
    delta=(c['length']-c['diameter'])/2
    s.capsule((0,-e-delta),(0,-e+delta),c['diameter']/2,pill,bronze)
    s.disc(0,0,3.1,navy,white)
    s.draw(arc(25,-1.29,1.04),None,white,3)
    s.arrow((12.65,21.55),(9.55,23.2),white,3,12)
    s.label(-21.5,25,'Outlet',23,white)
    s.arrow((-14,25),(-8.8,25),white,2.5,8)
    s.label(-21.5,-25,'Feed',23,white)
    s.arrow((-14,-25),(-5.5,-25),white,2.5,8)
    s.label(-20,0,'Spindle',21,white)
    s.arrow((-11.5,0),(-3.8,0),white,2.5,8)
    s.label(17,0,'180°',23,white)
    s.end()
    d.text(316,670,'Plan view with the top cover removed.',24,True,teal,'center')
    d.text(316,707,'Dashes mark the opening under the disc.',22,False,ink,'center')

def section(d,x,c,n,title):
    marker(d,x-267,153,n,title)
    s=Section(d,x,178,530,455,32,18)
    s.frame()
    t=c['top']
    b=c['seat']+c['deck_gap']
    f=c['flare_z']
    a=c['r']
    w=c['right'][0][0]
    l=c['lip']
    for k in (1,-1):
        rect(s,k*w,k*16,t+c['cover_gap'],36,walls,edge)
        s.draw([(k*16,b),(k*a,b),(k*a,f),(k*(a+l),t),(k*16,t)],rotor,teal)
    rect(s,-16,16,c['seat']-3,c['seat'],'#6C95A7',edge)
    s.disc(0,c['seat']+c['diameter']/2,c['diameter']/2,pill,bronze)
    s.label(0,c['seat']+c['diameter']/2,'Size 00',22,bronze)
    s.label(0,c['seat']-1.5,'Stationary backing plate',24,white)
    s.arrow((0,26.9),(w-.06,26.9),navy,2.5,10)
    s.arrow((0,26.9),(-w+.06,26.9),navy,2.5,10)
    s.label(0,28.8,f'{2*w:.2f} mm',22,navy)
    s.label(-9.7,17,'Disc',22,white)
    s.arrow((-11,15.4),(-7.6,15.4),white,2.5,10)
    s.end()
    d.text(x,670,f'{2*(a+l):.2f} mm opening at the top',24,True,teal,'center')
    d.text(x,707,f'{2*a:.2f} mm slot at the backing plate',22,False,ink,'center')

def main():
    cs=json.loads(next((ROOT/'run_261230_0140').glob('config*.json')).read_text())['configs']
    cs={c['cavity']:c for c in cs if c['pill']=='size00'}
    dest=ROOT/f"metering_disc_{datetime.now():%y%m%d_%H%M}.pdf"
    if dest.exists():raise FileExistsError(dest)
    d=Plate(dest)
    d.pdf.setTitle('Horizontal metering disc')
    d.box(0,0,d.W,d.H,white)
    d.box(0,0,d.W,92,navy)
    d.box(0,92,d.W,5,rotor)
    d.text(29,60,'Horizontal metering disc',43,True,white)
    d.text(1760,58,'H24   /   84 mm diameter   /   25 mm offset   /   24.75 mm through-slot',26,False,'#C5E2E7','right')
    plan(d,cs['straight'])
    section(d,911,cs['straight'],'2','Straight slot at the inlet')
    section(d,1495,cs['flare'],'3','Flared slot at the inlet')
    d.box(0,747,1800,83,pale)
    d.text(900,798,'The capsule slides on the fixed plate until the rotating slot crosses the 17 × 31.2 mm outlet. Drawings show nominal positions.',24,True,ink,'center')
    d.save()
if __name__=='__main__':main()

"""Actual capsule projections at the second closure. The surrounding geometry is sectioned."""
import csv
from pathlib import Path
from reportlab.lib.colors import HexColor
from model_261230_1440 import DATA,ROOT

class Cutaway:
    def __init__(self,paper):
        self.paper=paper
        self.c=paper.c
        path=ROOT/'validation/inlet_poses_261230_1553.csv'
        with path.open() as f:
            rows=list(csv.DictReader(f))
        self.pair=[r for r in rows if r['turn']=='2']
        assert [r['design'] for r in self.pair]==['fixed_flush15','vslow15']
        assert all(r['lead']=='3' for r in self.pair)
        assert self.pair[0]['seat']==self.pair[0]['exited']=='3'
        assert all(r['wall']=='95' and r['lead']=='3' and r['drops']=='0' for r in rows[5:])
        assert all(r['clean']=='1' for r in rows[:5])
        sol=DATA['geometries']['G140-L04']['H24']
        right=sol['static'][95]
        assert right['role']=='throat_right'
        self.lip=min(v[1] for v in right['vertices'])
        self.xwall=min(v[0] for v in right['vertices'])
        c=DATA['configs']['G140-L04']['BI1']
        self.radius=c['diameter']*.5
        self.half=c['length']*.5-self.radius
        self.seat=c['seat']
    def line(self,a,b,col,w=1):
        self.c.setStrokeColor(HexColor(col));self.c.setLineWidth(w)
        self.c.line(a[0],792-a[1],b[0],792-b[1])
    def paint(self,top):
        self.c.saveState()
        for j,r in enumerate(self.pair):
            x0=38+274*j
            x=lambda y:x0+6+5.34*(y+30)
            z=lambda side:top+81+5.34*side
            color=['#007568','#B94723'][j];light=['#91E2C8','#FFC18A'][j]
            self.paper.rect(x0,top,262,166,'#F1F6F7')
            self.paper.txt(x0+9,top+16,['LOCKED    /    Fully seated','ORBITING    /    Caught at the lip'][j],10,'B',color)
            self.paper.txt(x0+9,top+31,['Five clean releases','Five empty turns'][j],9,'A','#38566A')
            xl,xr=x(self.lip),x(-self.lip)
            for side in (-1,1):
                a,b=sorted((z(side*8.4),z(side*self.xwall)))
                self.paper.rect(xl,a,xr-xl,b-a,'#BFD0D6')
            self.line((x(-30),z(0)),(xr,z(0)),'#95ACB5',.6)
            self.line((xl,z(-8.4)),(xl,z(8.4)),'#7B949E',.7)
            xx,yy,ux,uy=[float(r[k]) for k in ('x','y','ux','uy')]
            ends=[(x(yy+i*self.half*uy),z(xx+i*self.half*ux)) for i in (-1,1)]
            assert abs(yy+abs(self.half*uy)+self.radius-self.lip-float(r['overlip']))<1e-5
            self.c.setLineCap(1)
            for col,w in ((color,2*self.radius*5.34+1.7),(light,2*self.radius*5.34),(color,1.35)):
                self.line(*ends,col,w)
            self.c.setLineCap(0)
            if j:
                self.c.setFillColor(HexColor(color))
                self.c.circle(xl,792-z(self.xwall),2.5,fill=1,stroke=0)
                self.line((xl,z(self.xwall)),(xl+19,top+114),color,.8)
                self.paper.txt(xl+22,top+117,'Right wall',8,'B',color)
            self.paper.txt(x0+9,top+156,f"Yaw {float(r['yaw']):.1f}°    /    Tilt {float(r['pitch']):.1f}°",9,'B',color)
            self.paper.txt(x0+253,top+156,f"Nose +{float(r['overlip']):.2f} mm",9,'A','#38566A','r')
        self.c.restoreState()

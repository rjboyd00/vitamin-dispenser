"""Hopper motion-independent geometry, read from the same collision meshes as the simulation."""
from pathlib import Path
from datetime import datetime
import sys,json,csv,subprocess
import numpy as np
from scipy.spatial import ConvexHull
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'source'))
from hoppers_261231_1445 import ROOT,PAIRS,SPECS,shape,engine,records
from tooth_shapes_261231_1449 import Sheet, H,W,ink,text,muted,pale,grey,white,teal,green,rust,apricot

def load():
    raw=json.loads((ROOT/'input'/'hopper_vertices_261231_1446.json').read_text())
    specs={r['design']:r for r in csv.DictReader((ROOT/'input'/'hopper_specs_261231_1446.csv').open())}
    assert len(raw)==len(specs)==24
    # Verify each design includes its paired drive and that both arms were exercised.
    started={r['design'] for r in records('hopper') if r['turn']=='1'}
    parts={}
    for name,(sync,alt) in PAIRS.items():
        assert sync in started and alt in started
        assert engine.motion(sync)==engine.motion(alt)==[18,2.7,1.25,-1,.8,-2,1115,2]
        solids=[{p['id']:np.array(p['vertices']) for p in raw[n]} for n in (sync,alt)]
        assert specs[sync]['motion']=='sync' and specs[alt]['motion']=='opposed'
        assert all(np.array_equal(solids[0][i],solids[1][i]) for i in (65,130,131))
        parts[name]={g['id']:np.array(g['vertices'],float) for g in shape(sync,'H24') if g['id'] in (0,1,65,130,131)}
        assert all(np.array_equal(parts[name][i],solids[0][i]) for i in solids[0])
    return parts
parts=load()
def outline(a):
    return a[ConvexHull(a).vertices].tolist()

class HopperSheet(Sheet):
    def arrow(self,x,y,u,v,color=rust):
        d=np.array([u-x,v-y]);d=d/np.linalg.norm(d);normal=np.array([-d[1],d[0]])
        p=np.array([u,v]);q=p-d*10
        self.line([(x,y),q],color,3.4)
        self.line([q+5*normal,p,q-5*normal],color,0,fill=color)
    def wall(self,xy,tint,col):
        self.line(outline(xy),col,1.7,fill=tint)
    def neck(self,x,name):
        s=5.05
        self.t(x,190,'Straight neck' if name=='straight' else 'Tapered neck',19,True,ink,'m')
        for i in [0,1] if name=='straight' else [0]:
            v=parts[name][i]
            for sign in [1,-1]:
                a=np.column_stack((x+sign*v[:,0]*s,207+(116-v[:,2])*s))
                self.wall(a,'#C0D2DC',ink)
        self.t(x,227,'40 mm',17,True,ink,'m')
        self.t(x,345,'30 mm',17,True,ink,'m')
        self.arrow(x,243,x,315)
        self.t(x,377,'6 mm contraction' if name=='straight' else '28 mm contraction',16,False,muted,'m')
    def wing(self,x,name,label):
        s=6.5
        self.t(x,474,label,19,True,ink,'m')
        self.line([(x-111,582),(x+111,582)],grey,1.4,True)
        for i in (130,131):
            p=parts[name][i]
            p=p[np.isclose(p[:,1],-69.95)]
            self.wall(np.column_stack((x+s*p[:,0],582-s*(p[:,2]-45))),green,teal)
        self.arrow(x,499,x,572)
        self.t(x,609,f'{SPECS[name].slope:.2f} slope   /   {int(SPECS[name].bottom)} mm',16,False,muted,'m')
    def plan(self,x,name,label):
        s=5
        self.t(x,741,label,20,True,ink,'m')
        def transform(v):
            return np.column_stack((x+(v[:,1]+50)*s,833+s*v[:,0]))
        for i in (130,131):
            self.wall(transform(parts[name][i]),green,teal)
        self.wall(transform(parts[name][65]),'#C0D2DC',ink)
        self.arrow(x-91,833,x+6,833)
        if name=='fan':
            for u,x0 in [(12,-86),(20,24)]:
                self.t(x+x0,828, str(u),15,True,ink,'m')
        if name=='skew_cover':
            self.line([(x+50,753),(x+50,913)],grey,1.3,True)
        self.t(x,944,{'straight':'Constant 12 mm slot','fan':'12 to 20 mm toward drum','skew_cover':'6 mm diagonal setback'}[name],17,False,muted,'m')
    def side(self,x,name,label):
        self.t(x,1040,label,19,True,ink,'m')
        v=parts[name][65];v=v[np.isclose(v[:,0],-16)]
        s=6.45
        yz=np.column_stack((x-39+(v[:,1]+40)*s,1160-(np.minimum(v[:,2],65)-48.6)*s))
        self.wall(yz,'#C0D2DC',ink)
        if name!='straight':
            self.line([(x-39,1054),(x-39,1160-2.4*s),(x+25.5,1160)],grey,1.5,True)
        entry=v[np.isclose(v[:,1],-40),2].min()
        start=1160-(entry-48.6)*s
        self.line([(x-54,start),(x-39,start)],rust,2)
        self.t(x-59,start+5,f'{entry:.0f} mm',16,True,rust,'r')
        self.line([(x+25,1160),(x+42,1160)],teal,2)
        self.t(x+47,1165,'48.6 mm',16,True,teal)
        self.arrow(x-105,1181,x+82,1181)
    def render(self):
        self.c.setTitle('Hopper geometry | Bottle neck, reservoir, and cover')
        self.rect(0,0,W,109,ink)
        self.t(39,34,'OPEN DISPENSER     /     RESERVOIR GEOMETRY',16,True,'#95DAD6')
        self.t(1060,34,'12 SHAPES    ×    2 WING MOTIONS',16,True,'#CBE2E9','r')
        self.t(38,83,'From the bottle neck to the staircase',41,True,white)
        self.t(39,149,'1    Bottle outlet',25,True)
        self.t(1060,149,'Front section    /    Arrows show intended feed direction',17,False,muted,'r')
        self.neck(171,'straight');self.neck(460,'taper')
        self.rect(624,177,437,207,'#EDF4F6')
        self.t(645,209,'Where the neck narrows',20,True)
        for i,msg in enumerate(['Both outlets are 30 mm across. The straight','neck narrows over 6 mm, then runs straight','for 22 mm. The taper narrows over the full','28 mm and also changes the outlet ledges.']):
            self.t(645,240+i*24,msg,17,False,text,limit=397)
        self.t(645,359,'The reservoir sits below this opening.',17,True,teal)
        self.rect(39,398,1022,1,'#C6D4DA')
        self.t(39,433,'2    V-shaped reservoir',25,True)
        self.t(1060,433,'End sections    /    Dashes mark the 45 mm baseline',17,False,muted,'r')
        for x,name,label in zip((165,421,677,933),('straight','shallow','steep','lifted'),('Reference','Shallow','Steep','Lifted 4 mm')):
            self.wing(x,name,label)
        self.t(40,643,'Labels give vertical rise per unit of width and shelf-bottom height. The 12 mm center gap was also tested at 10.5 and 15 mm.',16.9,False,text,limit=1020)
        self.rect(39,661,1022,1,'#C6D4DA')
        self.t(39,697,'3    Slot and cover entrance',25,True)
        self.t(1060,697,'Top views    /    Teal wings span 30.9 mm and run 26.7 mm',17,False,muted,'r')
        for x,name,label in zip((195,550,905),('straight','fan','skew_cover'),('Reference','Fan opening','Skewed cover')):
            self.plan(x,name,label)
        self.rect(39,966,1022,1,'#C6D4DA')
        self.t(39,1000,'4    Clearance under the cover',25,True)
        self.t(1060,1000,'Side views    /    Dashes show the reference underside',17,False,muted,'r')
        for x,name,label in zip((195,550,905),('straight','raised_cover','bevel_cover'),('Reference','Raised entrance','Beveled entrance')):
            self.side(x,name,label)
        self.t(39,1210,'The three undersides meet at 48.6 mm. A combined geometry also pairs the fan opening with the beveled cover.',17,False,text,limit=1020)
        self.rect(0,1232,W,H-1232,ink)
        self.t(39,1267,'Each geometry was tested twice with the same alternating stairs',23,True,white)
        self.t(39,1299,'The two reservoir wings moved either together or 180° apart during a 111 ms pulse. The stairs stayed 180° apart at 18 Hz.',17,False,'#DEF0F1',limit=1020)
        self.t(39,1332,'STATIC SECTIONS AT REST     /     SEPARATE SCALES BY ROW     /     MODEL DIMENSIONS IN MILLIMETERS',15,True,'#95DAD6')
if __name__=='__main__':
    tag=datetime.now().strftime('%y%m%d_%H%M')
    dest=HERE/f'hopper_geometry_{tag}.pdf'
    if dest.exists():raise FileExistsError(dest)
    h=HopperSheet(dest);h.render();h.save()
    subprocess.run(['pdftoppm','-png','-r','192','-singlefile',str(dest),str(dest.with_suffix(''))],check=True)
    print(dest)

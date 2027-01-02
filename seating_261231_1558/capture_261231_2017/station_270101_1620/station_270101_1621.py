"""Assembly layout in the 17.70 V coordinates. Reference geometry and proposed envelopes are separate groups."""
from pathlib import Path
from dataclasses import dataclass
import sys,json,math
import numpy as np
from scipy.spatial import ConvexHull
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)
ROOT=Path(__file__).resolve().parent
CAP=ROOT.parent
COUPON=CAP/'slidepack_270101_1600'
CUP=CAP/'cup_270101_1243'
STAMP='270101_1621'
def box(x,y,z):
    return cq.Solid.makeBox(x[1]-x[0],y[1]-y[0],z[1]-z[0],(x[0],y[0],z[0]))
def cylinder(x,y,z,r,h,d=(0,0,1)):
    return cq.Solid.makeCylinder(r,h,(x,y,z),d)
def annulus(x,y,z,r,inner,h):
    return cylinder(x,y,z,r,h).cut(cylinder(x,y,z-.1,inner,h+.2))
def span(a,b,s):return sorted([s*a,s*b])
def prism(p):
    p=np.round(p,5)
    for ax in (1,2,0):
        nums=np.unique(p[:,ax])
        if len(nums)!=2:continue
        a,b=nums
        q=np.delete(p[p[:,ax]==a],ax,1);r=np.delete(p[p[:,ax]==b],ax,1)
        if set(map(tuple,q))!=set(map(tuple,r)):continue
        plane=['YZ','XZ','XY'][ax]
        base=np.zeros(3);base[ax]=b if ax==1 else a
        return cq.Workplane(plane,origin=tuple(base)).polyline(q[ConvexHull(q).vertices].tolist()).close().extrude(b-a).val()
    h=ConvexHull(p);faces=[]
    for v in h.simplices:
        face=cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*xyz)for xyz in p[v]],close=True))
        faces.append(face)
    s=cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean()
    if s.Volume()<0:s=cq.Shape.cast(s.wrapped.Reversed())
    assert s.isValid() and abs(h.volume-s.Volume())<.0005,(p,h.volume,s.Volume())
    return s
def read(path):
    return cq.importers.importStep(str(path)).val()
def limits(s):
    b=s.BoundingBox()
    return np.array([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])
@dataclass
class Part:
    key:str
    shape:object
    color:str
    group:str
class Station:
    def __init__(self,drum=False):
        self.drum=drum
        self.parts=[]
        self.source=np.load(COUPON/'reference_270101_1600.npz')
        self.geo={int(k[1:].split('_')[0]):self.source[k]for k in self.source if k.endswith('_0')}
        self.feed();self.cassette();self.catch();self.chassis();self.actuators();self.electronics()
    def put(self,key,s,c,group='plan'):
        assert s.isValid() and len(s.Solids())>0 and s.Volume()>.00001,key
        self.parts.append(Part(key,s,c,group))
    def feed(self):
        for j in range(17,141):
            if j==18:continue
            color='B2C8D0';group='body'
            if 114<=j<=115:color='C7AD54';group='wings'
            if 116<=j<=126:color='008E95';group='left'
            if 127<=j<=140:color='D8814D';group='right'
            if j in (108,109,110,113):color='3D657B';group='spine'
            if j in (20,21,22,23):color='6DAFB0';group='ramp'
            if j in (84,85,86,87,88,89,90):color='509986';group='gate'
            s=prism(self.geo[j])
            if j in (76,77,81,92):
                s=s.cut(cylinder(0,-56.60,41.8,18.50,48))
            # Partition overlapping primitives in the fixed reference wall, retaining their union.
            if j in (76,77):
                for k in ([19,20,27]+list(range(41,49)) if j==76 else [19,20,53]+list(range(67,75))):
                    s=s.cut(prism(self.geo[k]))
                if self.drum:s=s.cut(cylinder(0,-15.2,0,22.45,3,(0,1,0)))
            if j in (19,20):s=s.cut(prism(self.geo[21]))
            if j in (22,23):s=s.cut(prism(self.geo[83]))
            if j in (24,50):s=s.cut(prism(self.geo[j+3]))
            if j==17:s=s.cut(prism(self.geo[18]))
            if self.drum and j==19:s=s.cut(cylinder(0,-20.,0,4.45,6,(0,1,0)))
            if j==78:
                for sign in (-1,1):
                    s=s.cut(box(span(2.4,8.4,sign),(-64,-49),(-3,2)))
            self.put('ref_geom_'+str(j)if j!=78 else 'concept_link_windows',s,color,group)
        back=prism(self.geo[18]).cut(box((-7.35,7.35),(15.,19.5),(9.65,22.15)))
        if self.drum:back=prism(self.geo[18]).cut(cylinder(0,15.,0,4.45,5,(0,1,0)))
        self.put('revised_back_wall',back,'B2C8D0','body')
        for j in (157,158):
            self.put('ref_holdback_'+str(j),prism(self.geo[j]),'7757AE','jaw')
        y=-56.60
        self.put('neck_bore_32p4',annulus(0,y,42,18.2,16.2,63),'A6CCD8','neck')
        self.put('neck_collar',annulus(0,y,105,21,16.2,6),'6E96A2','neck')
        shoulder=cq.Solid.makeCone(19,32,18,(0,y,111)).cut(cq.Solid.makeCone(16.8,29.8,18,(0,y,111)))
        bottle=shoulder.fuse(annulus(0,y,129,32,29.8,96),cylinder(0,y,225,32,3)).clean()
        self.put('dummy_inverted_64',bottle,'D7E0DD','bottle')
        for i in range(3):
            self.put('bottle_rib_'+str(i),annulus(0,y,201+6*i,33,32,2),'92ACB1','bottle')
        self.put('bottle_band',annulus(0,y,143,32.4,32,32),'74ABA8','bottle')
    def cassette(self):
        if self.drum:
            module=read(CAP/'double_stop_270101_1503'/'assembly_saddle177_270101_1511.step')
            for i,solid in enumerate(module.Solids()):
                if i==2:continue
                self.put('drum_ref_'+str(i),solid,('237E83','F49836','','A7C9C8','577190','65727A')[i],'rotor')
            return
        for key,file,col in [('lower','guided_base_270101_1610','6389AB'),('saddle','guided_pull_270101_1610','F59832'),('lower_stop','stop_270101_1604','09816E')]:
            self.put('fit_'+key,read(COUPON/(file+'.step')),col,'slide')
    def catch(self):
        self.put('fit_locator',read(CUP/'locator_270101_1246.step'),'A3CAC7','scale')
        guard=read(CUP/'guard_270101_1252.step').Solids()
        assert len(guard)==13
        for j,s in enumerate(guard):
            color=['4C729B','E49B27','919DA2','889AA6'][j] if j<4 else ('CA5850' if j<12 else '0C9183')
            self.put('fit_guard_'+str(j),s,color,'collar'if j<4 else ('optics'if j<12 else 'cup'))
        # A non-load-bearing roof around the full cup opening. Give the collar tabs clearance.
        roof=box((-20.5,20.5),(-25.3,25.3),(-32.5,-31.2)).cut(box((-8.2,8.2),(-16.3,16.3),(-33,-31)))
        for sign in (-1,1):
            roof=roof.cut(box((-12.3,6.3),span(19.2,25.5,sign),(-33,-31)))
            for side in (-1,1):self.put(f'beam_{sign}_{side}',box(span(31.5,34.5,side),span(5,7,sign),(-33.0,-32.55)),'E65448','ir')
        self.put('proposal_bounce_roof',roof,'456B85','roof')
        self.put('weigh_pan',box((-24,24),(-29,29),(-64,-61)),'6A8798','scale')
        self.put('load_button',cylinder(0,0,-75,6,11),'8D9FAB','scale')
        self.put('TAL221_space',box((-6,6),(-40,7),(-81,-75)),'CCD0D2','scale')
        self.put('scale_pedestal',box((-12,12),(-44,-28),(-103,-81)),'537B95','scale')
        # A separate outer spill pan has no contact with the isolated weighing pan.
        tray=box((-38,38),(-49,44),(-103,-92)).cut(box((-36,36),(-47,42),(-101,-91)))
        tray=tray.cut(box((-13,13),(-45,-27),(-104,-91)))
        self.put('catch_spill_pan',tray,'95BABE','scale')
    def chassis(self):
        self.put('base_160x210',box((-80,80),(-120,90),(-112,-103)),'394D63','frame')
        for s in (-1,1):
            self.put(f'stanchion_{s}',box(span(51,63,s),(-109,-97),(-103,105)),'678599','frame')
            self.put(f'mount_{s}',box(span(38,51,s),(-104,13),(-8.,3.)),'678599','bracket')
            self.put(f'cross_support_{s}',box(span(20.,38.,s),(-39.,-29.),(-1.,2.)),'829FAF','bracket')
        top=box((-63,63),(-97,-32),(97.,105.)).cut(cylinder(0,-56.6,96,18.7,11))
        self.put('bottle_cradle',top,'788FA2','frame')
        for i,(x,y)in enumerate([(-72,-114),(72,-114),(-72,81),(72,81)]):
            self.put(f'foot_{i}',cylinder(x,y,-115,5,3),'334352','frame')
        for s in (-1,1):
            self.put(f'guard_side_{s}',box(span(77,79,s),(-117,86),(-103,95)),'ADC9D5','shield')
        self.put('guard_rear',box((-77,77),(-119,-117),(-103,95)),'ADC9D5','shield')
        self.put('guard_access_panel',box((-77,77),(86,88),(-103,95)),'AECFDB','shield')
        self.put('guard_switch',box((-76,-62),(64,84),(61,78)),'DC5D46','control')
        self.put('switch_tongue',box((-72,-66),(84,86),(66,73)),'F4B84F','control')
    def actuators(self):
        # Shaft and eccentric locations are reference envelopes. Cam conversion is unresolved.
        self.put('stair_motor',box((37,69),(-62.6,-50.6),(-23,-13)),'344667','motor')
        self.put('stair_gearbox',box((28,37),(-62.6,-50.6),(-23,-13)),'CB9559','motor')
        self.put('crank_axis',cylinder(-19,-56.6,-18,1.5,47,(1,0,0)),'7C8C9A','motor')
        for s in (-1,1):
            x=5.4*s
            self.put(f'cam_{s}',cylinder(x-1.3,-56.6,-18,5,2.6,(1,0,0)).cut(cylinder(-19,-56.6,-18,1.5,47,(1,0,0))),'B89F57','motor')
            self.put(f'link_{s}',box((x-1.1,x+1.1),(-57.6,-55.6),(-13.,4.2)),'B89F57','motor')
            self.put(f'crank_block_{s}',box(span(12,18,s),(-62,-51),(-25,-11)).cut(cylinder(-19,-56.6,-18,2,47,(1,0,0))),'65788D','motor')
        if self.drum:
            self.put('gearbox_992_space',box((-6,6),(45,70),(-5,5)),'66778E','drive')
            self.put('motor_spindle',cylinder(0,35.,0,1.5,10,(0,1,0)),'C5A363','drive')
        else:
            self.put('floor_drive_space',box((-12,12),(47,78),(5.,27.)),'66778E','drive')
            self.put('floor_rod',cylinder(0,26,16,1.6,21,(0,1,0)),'A0B1B6','drive')
        self.put('jaw_servo',box((-58,-37),(-12,12),(10.,34.)),'7757AE','servo')
        self.put('yoke_envelope',box((-37,-36),(-7,7),(18.,28.)),'BE9364','servo')
    def electronics(self):
        self.put('dry_electronics_tray',box((-72,-69),(-79,60),(-88,82)),'5A687B','electronics')
        for key,y,z,w,h in [('Pico_H',-68,7,21,51),('HX711',-15,-71,24,32),('DRV8833',-67,-36,18,25)]:
            self.put(key+'_board',box((-67,-65.4),(y,y+w),(z,z+h)),'198675','electronics')
            self.put(key+'_ic',box((-65.4,-62.),(y+4,y+w-4),(z+.32*h,z+.64*h)),'1E3545','electronics')
            for dy in [1.5,w-1.5]:
                for k in range(int((h-2)/2.54)):
                    zz=z+1.5+k*2.54
                    self.put(f'{key}_pad_{dy}_{k}',cylinder(-65.4,y+dy,zz,.63,.25,(1,0,0)),'DCA740','electronics')
    def export(self):
        asm=cq.Assembly(name='prototype_study')
        inventory=[]
        for p in self.parts:
            rgb=[float(c)/255 for c in bytes.fromhex(p.color)]
            opacity=.18 if p.group=='shield' else .52 if p.group in ('body','bottle','neck')else 1.
            asm.add(p.shape,name=p.key,color=cq.Color(*rgb,opacity))
            inventory.append(dict(key=p.key,group=p.group,bounds=limits(p.shape).round(6).tolist()))
        prefix='rotary'if self.drum else 'station'
        path=ROOT/f'{prefix}_{STAMP}.step'
        assert not path.exists()
        asm.export(str(path))
        box0=limits(read(path))
        print('Envelope',box0,'components',len(self.parts))
        assert np.allclose(box0,[[-80,-120,-115],[80,90,228]],atol=.001)
        with (ROOT/f'{prefix}_list_{STAMP}.json').open('x')as f:json.dump(inventory,f,indent=1)
if __name__=='__main__':
    for mode in [False,True]:Station(mode).export()

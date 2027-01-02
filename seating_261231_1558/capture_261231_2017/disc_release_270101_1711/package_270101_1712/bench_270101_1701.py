"""Two inert-blank challenge fixtures. Run in a new directory with CadQuery and trimesh.
The assembly is in world coordinates. Individual prints sit on local Z = 0."""
from pathlib import Path
from dataclasses import dataclass
import cadquery as cq, trimesh, numpy as np
import math, json, csv, sys
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)
here = Path(__file__).resolve().parent
stamp='270101_1701'
S=math.sin(math.radians(55)); C=math.cos(math.radians(55))
def pt(r,a):
    return (r*math.cos(math.radians(a)),r*math.sin(math.radians(a)))
def xyz(x,y,z):
    return (x,C*y-S*z,65+S*y+C*z)
def upright(s):
    return s.rotate((0,0,0),(1,0,0),55).translate((0,0,65))
def local(s):
    return s.translate((0,0,-65)).rotate((0,0,0),(1,0,0),-55)
def cyl(r,z0,z1,x=0,y=0):
    return cq.Solid.makeCylinder(r,z1-z0,(x,y,z0))
def ring(ri,ro,z0,z1):
    return cyl(ro,z0,z1).cut(cyl(ri,z0-1,z1+1))
def box(x,y,z):
    return cq.Solid.makeBox(x[1]-x[0],y[1]-y[0],z[1]-z[0],(x[0],y[0],z[0]))
def hexnut(af,id,z0,z1):
    return cq.Workplane("XY",origin=(0,0,z0)).polygon(6,af*2/math.sqrt(3)).extrude(z1-z0).val().cut(cyl(id/2,z0-1,z1+1))
def sector(ri,ro,a,b,z=0):
    return (cq.Workplane('XY',origin=(0,0,z)).moveTo(*pt(ri,a)).lineTo(*pt(ro,a))
      .threePointArc(pt(ro,(a+b)/2),pt(ro,b)).lineTo(*pt(ri,b))
      .threePointArc(pt(ri,(a+b)/2),pt(ri,a)).close().val())
def extr(w,dz,dy=0):
    return cq.Solid.extrudeLinear(w,[],(0,dy,dz))
def valid(s):
    assert len(s.Solids())==1 and s.isValid() and s.Volume()>0
    return s.Solids()[0]
def bounds(s):
    b=s.BoundingBox()
    return np.array([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])
def hit(s,t):
    a,b=bounds(s),bounds(t)
    if min(np.minimum(a[1],b[1])-np.maximum(a[0],b[0]))<1.e-7:return 0.
    return s.intersect(t).Volume()

@dataclass
class Bench:
    case:int
    L:float
    W:float
    T:float
    fit:float=22.10
    gap:float=.30
    span:float=13.80
    def __post_init__(self):
        self.ri=42-((self.W if self.L/self.W>=1.25 else self.L)+1.2+42-math.sqrt(42**2-(self.L/2)**2))
        self.mid=(self.ri+42)/2
        self.a=math.degrees(math.asin((self.L+2)/(2*self.mid)))
        self.h=max(1.4,round(self.T*3.5)*.2)
        self.u=self.gap+7+self.span
        self.end=30-2-14-self.span
        assert self.end>0 and self.gap>0 and self.h>self.gap
        self.ray=np.array([*pt(self.mid,30),self.T+.5])
        self.axis=np.array([*pt(1,120),0])
    def chord(self,r):
        return cq.Solid.makeCylinder(r,120,tuple(self.ray-60*self.axis),tuple(self.axis))
    def deck(self):
        base=box((-60,60),(-46,46),(-3,0)).fuse(ring(42,45,0,16))
        # Both normal and gravity-projected paths clear the entire 3 mm plate.
        half=self.a+6
        window=sector(self.ri-1,42,90-half,90+half)
        base=base.cut(extr(window,-4)).cut(extr(window,-4,-4*S/C))
        base=base.cut(cyl(3.25,-4,1)).cut(cyl(6.13,self.gap-1.60,1))
        for x in (-53,53):
            for y in (-30,30): base=base.cut(cyl(1.8,-4,1,x,y))
        for a in [0,30,90]:
            tick=box((41.7,45.5),(-.45,.45),(15.3,16.3)).rotate((0,0,0),(0,0,1),a)
            base=base.cut(tick)
        return valid(base.cut(self.chord(.65)).clean())
    def rotor(self):
        d=cyl(41.6,self.gap,self.h)
        for a in [0,120,240]:
            d=d.cut(extr(sector(self.ri,43,a-self.a,a+self.a,-1),5))
        d=d.fuse(cyl(17,self.gap,self.u+7))
        # A witness groove for each pocket, most of the grip remains smooth.
        for a in [0,120,240]:
            d=d.cut(cyl(1.15,self.h,self.u+8,*pt(17,a)))
        d=d.cut(cyl(9.8,-1,33)).cut(cyl(self.fit/2,-1,self.gap+7))
        d=d.cut(cyl(self.fit/2,self.u,33))
        return valid(d.clean())
    def leg(self):
        # Build in local coordinates, with a bottom plane at world Z=0.
        def yz(y,z):return ((z-65)*S+y*C,(z-65)*C-y*S)
        outline=[yz(-54,0),yz(54,0),yz(54,6),(46,-3),(-46,-3),yz(-54,6)]
        l=cq.Workplane("YZ",origin=(-7,0,0)).polyline(outline).close().extrude(14).val()
        for y in (-30,30):
            l=l.cut(cyl(1.8,-17,0,0,y))
            l=l.cut(box((-8,8),(y-3,y+3),(-11.2,-8.2)))
        return valid(l.clean())
    def parts(self):
        p={'deck':self.deck(),'rotor':self.rotor()}
        p.update(front_seat=ring(3.2,6,self.gap-1.6,self.gap),
          washer=ring(3.2,6,-4.6,-3),nut=hexnut(10,6,-9.6,-4.6),
          shoulder=cyl(3,self.gap-11.25,self.gap).fuse(cyl(4,self.gap,30+self.gap),
              cyl(6.5,30+self.gap,35.4+self.gap)).cut(
              cq.Workplane("XY",origin=(0,0,32+self.gap)).polygon(6,8/math.sqrt(3)).extrude(5).val()),
          lower=ring(4,11,self.gap,self.gap+7),upper=ring(4,11,self.u,self.u+7),
          shim1=ring(4,5.5,self.gap+28,self.gap+29),shim2=ring(4,5.5,self.gap+29,self.gap+30))
        leg=self.leg()
        for x in [-53,53]:
            p['leg'+str(x)]=leg.translate((x,0,0))
            for y in [-30,30]:
                k=f'{x}_{y}'
                p['M3_'+k]=cyl(1.5,-14,0).fuse(cyl(2.75,0,3)).translate((x,y,0))
                p['lock_'+k]=hexnut(5.5,3,-10.6,-8.2).translate((x,y,0))
        tray=box((-36,36),(-1,47),(0,42)).cut(box((-34,34),(1,45),(2,44)))
        p['tray']=local(tray)
        return {k:valid(s) for k,s in p.items()}
    def checks(self,p):
        # Rotating solid wholly within these two coaxial, full-circle bounds.
        sleeve=ring(self.fit/2,17,self.gap,self.u+7+self.end).fuse(
             ring(9.8,17,self.gap+7,self.u+self.end),ring(17,41.6,self.gap,self.h+self.end))
        pairs={}
        for i,(k,s) in enumerate(p.items()):
            for n,t in list(p.items())[:i]:
                overlap=hit(s,t)
                if overlap>1e-6:pairs[k+'/'+n]=overlap
        held=[s for k,s in p.items() if k not in ('rotor','lower','upper')]
        sweep=max(hit(sleeve,s) for s in held)
        ray=max(hit(self.chord(.5),s) for s in [*held,sleeve])
        assert max(sweep,ray)<1.e-6 and not pairs,(sweep,ray,pairs)
        # Every straight vertical trajectory under the top aperture clears the rear stand.
        aperture=sector(self.ri-1,42,90-self.a-6,90+self.a+6)
        path=extr(aperture,-61*C,-61*S)
        here=max(hit(s,path) for k,s in p.items() if k!='tray')
        assert here<1.e-6,here
        return dict(slot_inner_mm=self.ri,half_deg=self.a,rotor_top_mm=self.h,
             printed_plate_mm=self.h-self.gap,running_gap_mm=self.gap,axial_float_mm=self.end,
             bearing_center_spacing_mm=7+self.span,radial_gap_mm=42-41.6,
             chord_mid_mm=self.ray.tolist(),chord_axis=self.axis.tolist(),
             part_pairs=len(p)*(len(p)-1)//2,static_collisions_mm3=pairs,
             max_full_sweep_intersection_mm3=sweep,max_d1_chord_intersection_mm3=ray,
             max_vertical_61mm_path_intersection_excluding_tray_mm3=here)
fixtures=[Bench(2566,9.4,6,3.4),Bench(10429,12.7,6.1,3.2)]


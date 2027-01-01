"""Three toes times two inner-rib shapes on one retained rotor. All dimensions mm."""
from dataclasses import dataclass
from pathlib import Path
import json,sys
import numpy as np
from scipy.spatial import ConvexHull
D=Path(__file__).resolve().parent
STAMP='270101_1439'
sys.path.insert(0,str(D.parent/'retained_270101_1226'))
from oval_270101_1238 import cap,specimen,DIMS,TOP,HALF,EDGE
FLOOR=np.sqrt(21.8**2-4.58**2)-4.66-.55
Y0,Y1=-12.20,3.105
HEIGHT=TOP-FLOOR
TOES=[2.25,2.70,3.00]

@dataclass(frozen=True)
class Rib:
    toe:float
    split:bool
    @property
    def name(self):return ('bevel' if self.split else 'slope')+str(round(100*self.toe))
    @property
    def rise(self):return (HALF-self.toe)/.30 if self.split else HEIGHT
    @property
    def slope(self):return (HALF-self.toe)/self.rise
    def halfwidth(self,h):return min(HALF,self.toe+self.slope*h)
    def section(self):
        xz=[(self.toe,FLOOR),(EDGE,FLOOR),(EDGE,TOP),(HALF,TOP)]
        if self.split:xz.append((HALF,FLOOR+self.rise))
        return xz
    def prism(self,xz,s):
        return cap.profile([(s*x,z)for x,z in xz],Y0,Y1)
    def exported(self,part):
        meta=cap.print_part(self.name,part)
        # Check STL coordinates independently against the projected throat at three axial cuts.
        mesh=cap.trimesh.load(str(D/f'{self.name}_{STAMP}.stl'))
        tris=np.array(mesh.triangles)
        errs=[]
        for y in [Y0+.23,(Y0+Y1)/2,Y1-.23]:
            for h in [.01,self.rise*.4,self.rise-.01,HEIGHT-.03]:
                q=np.array([y,h+FLOOR])
                # Intersections of +X line with all triangles using barycentric coordinates in YZ.
                t=tris[:,0]
                m=np.swapaxes((tris[:,1:]-t[:,None])[:,:,1:],1,2)
                valid=abs(np.linalg.det(m))>1.e-7
                ab=np.linalg.solve(m[valid],(q-t[valid,1:])[...,None]).squeeze(2)
                keep=(ab.min(1)>-1.e-8)&(ab.sum(1)<1+1.e-8)
                x=(t[valid,0]+np.sum(ab*(tris[valid,1:,0]-t[valid,0,None]),1))[keep]
                for sign in [-1,1]:
                    hits=x[x*sign>0]*sign
                    errs.append(abs(hits.min()-self.halfwidth(h)))
                    errs.append(abs(hits.max()-EDGE))
        assert max(errs)<.00001
        return dict(**meta,max_section_error_mm=max(errs),stl_intersections=len(errs))
    def check(self,common,base,access):
        ribs=[self.prism(self.section(),s)for s in (-1,1)]
        new=cap.single(base.fuse(*ribs))
        # Verify exact equality to the old rib plus one triangular wedge per side.
        wedges=[self.prism([(self.toe,FLOOR),(HALF,FLOOR),(HALF,FLOOR+self.rise)],s)for s in (-1,1)]
        reference=cap.single(common['insert'].fuse(*wedges))
        assert abs(reference.cut(new).Volume())+abs(new.cut(reference).Volume())<1.e-5
        extra=new.Volume()-common['insert'].Volume()
        assert abs(extra-(HALF-self.toe)*self.rise*(Y1-Y0))<1.e-5
        group=dict(common,insert=new)
        fit=cap.nominal_fit(group)
        assert abs(fit['insert_bolt']-.1)<1.e-5
        # Guided straight-lift check with the bolt displaced by its own radial play.
        lifted=new.translate((0,0,.21))
        bolt=group['bolt'].translate((0,0,.10))
        clash=lifted.intersect(bolt).Volume()
        assert clash>1.e-4
        pts=np.array([v.toTuple()for v in new.Vertices()])
        radius=np.hypot(pts[:,0],pts[:,2]).max()
        assert abs(radius-21.8)<1.e-6
        assert np.allclose(pts.min(0),[-4.58,Y0,5.90])and np.allclose(pts.max(0),[4.58,12.175,21.8])
        # Everything added fits inside the largest bevel envelope, whose tool access was checked.
        assert abs(new.cut(access).Volume())<1.e-5
        q=dict(toe=self.toe,flat=2*self.toe,section=self.section(),rise=self.rise,
            dx_dz=self.slope,axial=[Y0,Y1],added_mm3=extra,max_radius_mm=radius,
            guided_lift_021_interference_mm3=clash,gaps=fit,mesh=self.exported(new))
        cap.assembly('reference_'+self.name,group)
        return q

def build():
    cap.HERE=D
    cap.STAMP=STAMP
    common,row,_=specimen()
    base,_=cap.plug(DIMS)
    assert abs(row.face-Y1)<1.e-8 and abs(row.floor-FLOOR)<1.e-8
    largest=Rib(2.25,False)
    envelope=cap.single(base.fuse(*[largest.prism(largest.section(),s)for s in (-1,1)]))
    result=dict(access=cap.drill_access(common['rotor'],envelope,common['shaft']),variants={})
    for toe in TOES:
        kink=Rib(toe,True)
        straight=Rib(toe,False)
        p=np.array(kink.section())
        assert np.allclose(p[sorted(ConvexHull(p).vertices)],straight.section())
        for rib in (kink,straight):
            result['variants'][rib.name]=rib.check(common,base,envelope)
            print(rib.name,rib.rise,result['variants'][rib.name]['mesh'],flush=True)
    with (D/f'fits_{STAMP}.json').open('x')as f:json.dump(result,f,indent=2)
if __name__=='__main__':build()

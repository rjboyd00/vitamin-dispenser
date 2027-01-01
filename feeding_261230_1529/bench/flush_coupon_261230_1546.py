"""Static V-channel coupons. All dimensions in mm. Run with CadQuery, Trimesh, NumPy, and ReportLab."""
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from collections import Counter
import json,math
import cadquery as cq
import numpy as np
import trimesh as tm
HERE=Path(__file__).resolve().parent
LENGTH=36.
SLOT=2.8
MARGIN=(.30,.80,1.50)
WALL=0.0
FLOOR=1.6
DEPTH=2.
LAND=2.8

@dataclass(frozen=True)
class Coupon:
    name:str
    diameter:float
    marks:int

    @property
    def height(self):
        return FLOOR+DEPTH+(self.diameter+MARGIN[-1]-SLOT)/2+WALL

    @property
    def lanes(self):
        x=6.
        for extra in MARGIN:
            w=self.diameter+extra
            yield x+w/2,w
            x+=w+LAND

    def section(self):
        top=self.height
        rim=top-WALL
        p=[(0,0),(0,top)]
        for i in range(self.marks):
            u=1.8+i*2.4
            p.extend([(u-.8,top),(u,top-.8),(u+.8,top)])
        for x,w in self.lanes:
            a,b=x-w/2,x+w/2
            toe=rim-(w-SLOT)/2
            p.extend([(a,rim),(x-1.4,toe),(x-1.4,toe-DEPTH),
                      (x+1.4,toe-DEPTH),(x+1.4,toe),(b,rim)])
        p.extend([(b+3,top),(b+3,0)])
        return p

    def body(self):
        shape=cq.Workplane('XY').polyline(self.section()).close().extrude(LENGTH)
        return shape.rotate((0,0,0),(1,0,0),90).translate((0,LENGTH,0)).val()

    def export(self,stamp):
        out=HERE/f'v_flush_{self.name.lower()}_{stamp}.stl'
        assert not out.exists()
        body=self.body()
        assert body.isValid() and len(body.Solids())==1
        cq.exporters.export(body,str(out))
        mesh=tm.load_mesh(out,process=True)
        assert mesh.is_watertight and mesh.is_volume and mesh.is_winding_consistent and mesh.euler_number==2
        assert len(mesh.split(only_watertight=False))==1
        counts=Counter(tuple(sorted(v)) for v in mesh.edges)
        assert set(counts.values())=={2} and mesh.area_faces.min()>1e-5
        assert np.allclose(mesh.bounds,[(0,0,0),(self.section()[-1][0],LENGTH,self.height)],atol=5e-6,rtol=0)
        assert math.isclose(body.Volume(),mesh.volume,rel_tol=2e-6)
        # Recover the actual STL ends. Every planned section corner must appear exactly once at either end.
        expected=np.array([[x,y,z] for y in [0,LENGTH] for x,z in self.section()])
        assert len(expected)==len(mesh.vertices)
        dist=np.linalg.norm(expected[:,None,:]-mesh.vertices[None,:,:],axis=-1)
        assert np.max(dist.min(axis=1))<5e-6 and np.max(dist.min(axis=0))<5e-6
        pts=mesh.vertices[np.argmin(dist,axis=1)][:len(self.section()),:][:,[0,2]]
        lanes=[]
        for j,(x,w) in enumerate(self.lanes):
            i=2+self.marks*3+j*6
            b,c,d,e,f,g=pts[i:i+6]
            assert abs(b[1]-self.height)<5e-6 and abs(g[1]-self.height)<5e-6
            assert np.allclose([g[0]-b[0],f[0]-c[0],c[1]-d[1],f[1]-e[1]],
                               [w,SLOT,DEPTH,DEPTH],rtol=0,atol=5e-6)
            assert abs((b[1]-c[1])-(c[0]-b[0]))<5e-6 and abs((g[1]-f[1])-(g[0]-f[0]))<5e-6
            r=self.diameter/2
            center_height=c[1]+math.sqrt(2)*r-SLOT/2
            assert SLOT/2<r/math.sqrt(2)<w/2 and b[1]<center_height
            assert center_height-r-d[1]>2.
            lanes.append(dict(mouth_mm=round(w,2),center_x_mm=round(x,3),
                              seated_blank_floor_clearance_mm=round(center_height-r-d[1],4)))
        return dict(file=out.name,marks=self.marks,shoulder_mm=WALL,nominal_diameter_mm=self.diameter,channels=lanes,
                    bounds_mm=np.round(mesh.extents,3).tolist(),volume_mm3=round(float(mesh.volume),2),
                    triangles=len(mesh.faces),manifold=True,closed_solid_count=1,
                    max_corner_error_mm=float(dist.min(axis=0).max()))

if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    coupons=[Coupon('H22',7.6,1),Coupon('H24',8.56,2)]
    checks=[c.export(stamp) for c in coupons]
    print(json.dumps(checks,indent=2),flush=True)
    with (HERE/f'flush_checks_{stamp}.json').open('x') as f:json.dump(checks,f,indent=2)

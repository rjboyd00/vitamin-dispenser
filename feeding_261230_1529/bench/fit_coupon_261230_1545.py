"""Static V-channel coupons. All dimensions in mm. Run with CadQuery, Trimesh, NumPy, and ReportLab."""
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from collections import Counter
import json,math
import cadquery as cq
import numpy as np
import trimesh as tm
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

HERE=Path(__file__).resolve().parent
LENGTH=36.
SLOT=2.8
MARGIN=(.30,.80,1.50)
WALL=2.4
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
            p.extend([(a,top),(a,rim),(x-1.4,toe),(x-1.4,toe-DEPTH),
                      (x+1.4,toe-DEPTH),(x+1.4,toe),(b,rim),(b,top)])
        p.extend([(b+3,top),(b+3,0)])
        return p

    def body(self):
        shape=cq.Workplane('XY').polyline(self.section()).close().extrude(LENGTH)
        return shape.rotate((0,0,0),(1,0,0),90).translate((0,LENGTH,0)).val()

    def export(self,stamp):
        out=HERE/f'v_fit_{self.name.lower()}_{stamp}.stl'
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
            i=2+self.marks*3+j*8
            a,b,c,d,e,f,g,h=pts[i:i+8]
            assert np.allclose([g[0]-b[0],h[0]-a[0],f[0]-c[0],a[1]-b[1],h[1]-g[1],c[1]-d[1],f[1]-e[1]],
                               [w,w,SLOT,WALL,WALL,DEPTH,DEPTH],rtol=0,atol=5e-6)
            assert abs((b[1]-c[1])-(c[0]-b[0]))<5e-6 and abs((g[1]-f[1])-(g[0]-f[0]))<5e-6
            r=self.diameter/2
            center_height=c[1]+math.sqrt(2)*r-SLOT/2
            assert SLOT/2<r/math.sqrt(2)<w/2 and b[1]<center_height<a[1]
            assert center_height-r-d[1]>2.
            lanes.append(dict(mouth_mm=round(w,2),center_x_mm=round(x,3),
                              seated_blank_floor_clearance_mm=round(center_height-r-d[1],4)))
        return dict(file=out.name,marks=self.marks,nominal_diameter_mm=self.diameter,channels=lanes,
                    bounds_mm=np.round(mesh.extents,3).tolist(),volume_mm3=round(float(mesh.volume),2),
                    triangles=len(mesh.faces),manifold=True,closed_solid_count=1,
                    max_corner_error_mm=float(dist.min(axis=0).max()))

def guide(coupons,stamp):
    for font,mac,linux in [('A','Arial','DejaVuSans'),('B','Arial Bold','DejaVuSans-Bold')]:
        f=Path('/System/Library/Fonts/Supplemental')/(mac+'.ttf')
        if not f.exists():f=Path('/usr/share/fonts/truetype/dejavu')/(linux+'.ttf')
        pdfmetrics.registerFont(TTFont(font,str(f)))
    dest=HERE/f'fit_guide_{stamp}.pdf'
    assert not dest.exists()
    c=Canvas(str(dest),pagesize=(612,792))
    c.setTitle('Static fit comparison for two long-capsule channels')
    ink='#132F43';teal='#00685E';blue='#386476'
    def txt(x,y,s,size=10,f='A',color=ink,center=False):
        width=pdfmetrics.stringWidth(s,f,size)
        if center:x-=width/2
        assert x>=5 and x+width<599,(s,x,width)
        c.setFillColor(HexColor(color));c.setFont(f,size);c.drawString(x,792-y,s)
    def para(y,s,end):
        for j,line in enumerate(simpleSplit(s,'A',11,534)):
            assert y+j*14<=end
            txt(38,y+j*14,line,11)
    txt(38,31,'OPEN DISPENSER    /    STATIC FIT CHECK    /    INERT BLANKS ONLY',9,'B',teal)
    txt(38,66,'Three widths, one V profile',24,'B')
    para(91,'Print flat base down and channels up at 100% scale in millimeters. Look into the open end with the edge marks on the left. Width increases from left to right. Each added clearance is total, shared by the two sides.',130)
    for coupon,y in zip(coupons,[161,339]):
        txt(38,y,f"{coupon.name}    /    {coupon.marks} edge mark"+('s' if coupon.marks==2 else '')+f"    /    {coupon.diameter:.2f} mm reference diameter",13,'B',teal)
        s=9.25
        start=(612-s*coupon.section()[-1][0])/2
        base=792-y-149
        path=c.beginPath();path.moveTo(start,base)
        for x,z in coupon.section()[1:]:path.lineTo(start+x*s,base+z*s)
        path.close()
        c.setLineWidth(.85);c.setStrokeColor(HexColor(blue));c.setFillColor(HexColor('#DCE9EC'));c.drawPath(path,1,1)
        for (x,w),extra in zip(coupon.lanes,MARGIN):
            u=start+x*s
            r=coupon.diameter/2
            cz=coupon.height-WALL-(w-SLOT)/2+math.sqrt(2)*r-SLOT/2
            c.setStrokeColor(HexColor('#A1671D'));c.setFillColor(HexColor('#FFF0CC'))
            c.circle(u,base+cz*s,r*s,stroke=1,fill=1)
            txt(u,y+24,f'{w:.2f} mm',11,'B',ink,True)
            txt(u,792-base-cz*s+3,f'+{extra:.2f}',10,'B',ink,True)
    txt(38,520,'What to measure',14,'B',teal)
    para(542,'All channels are 36 mm long. Each has 45° banks, 2.4 mm vertical shoulders above the banks, and a 2.8 mm center slot recessed 2.0 mm below the bank tips. A centered reference blank rests on the two slopes. The drawing shows an end view, enlarged for clarity.',590)
    para(602,'Measure the printed mouth widths at both ends and the maximum diameter of each inert blank. Actual total clearance equals measured mouth width minus blank diameter. Record surface finish and print direction. Keep these consistent across the three lanes.',651)
    para(662,'Use the same blank in each lane, aligned lengthwise. Check whether it seats, rocks, rubs, or wedges. Raise one end slowly and record the angle at first motion and whether the blank clears the channel. Repeat from the other end and note any difference.',711)
    txt(38,724,'Limit of this test',11,'B',teal)
    para(741,'This static width comparison cannot establish bridge frequency, moving-tooth clearance, capsule damage, or dosing reliability. It omits the bottle, teeth, drive, damping layer, and drum.',773)
    c.save()

if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    coupons=[Coupon('H22',7.60,1),Coupon('H24',8.56,2)]
    checks=[c.export(stamp) for c in coupons]
    print(json.dumps(checks,indent=2),flush=True)
    with (HERE/f'fit_checks_{stamp}.json').open('x') as f:json.dump(checks,f,indent=2)
    guide(coupons,stamp)

"""Build and inspect eight single-pocket drums. Millimeters, Y along the shaft."""
from pathlib import Path
from datetime import datetime
from math import sqrt
from itertools import combinations
import csv, json, os, sys
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMBA_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[name]='1'
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_Options
BOPAlgo_Options.SetParallelMode_s(False)
ROOT=Path(__file__).resolve().parent
R,HALF,FLARE=22.,14.8,.85
# Span along the shaft, width at the floor, center depth, cover gap.
DIMS={
    'R71':(4.25,8.25,7.65,5.10),
    'U051':(5.55,10.20,9.65,6.10),
    'A150':(19.65,7.65,7.25,20.25),
    'U028':(4.50,9.30,8.75,5.10),
    'U061':(5.55,7.48,12.65,6.10),
    'U071':(6.95,12.20,11.65,7.50),
    'A114':(16.20,7.65,5.75,16.80),
    'A138':(18.15,9.60,6.50,18.75)
}
UP='0B9588'
AX='347FA7'

def rod(radius,a,b,x=0.,z=0.):
    return cq.Solid.makeCylinder(radius,b-a,(x,a,z),(0,1,0))

def key(add):
    return rod(5.5+add,-16,16).cut(cq.Solid.makeBox(16,34,6,(-8,-17,4.2+add))).clean()

def validate(test,msg):
    if not test:raise ValueError(msg)

class Drum:
    def __init__(self,k,values):
        self.k=k
        self.span,self.width,self.depth,self.guide=values
        self.seat=R-self.depth
        self.h=min(20.05,R-.38*self.depth)
        self.color=AX if k[0]=='A' else UP
        self.posture='Lengthwise' if k[0]=='A' else 'Upright'

    def make(self):
        b,r,z,h=self.span/2,self.width/2,self.seat,self.h
        validate(0<b<HALF and 4.35<z<h<sqrt(R*R-r*r),self.k)
        profile=[(-r,z),(r,z),(r,h),(r+FLARE,23),(-r-FLARE,23),(-r,h)]
        pocket=cq.Workplane('XZ',origin=(0,b,0)).polyline(profile).close().extrude(2*b).val()
        part=rod(R,-HALF,HALF).cut(key(.15)).cut(pocket)
        for x in (-13,13):part=part.cut(rod(1.25,-16,-8.8,x))
        self.solid=part.clean().Solids()[0]
        return self.solid

    def inspect(self,s):
        validate(s.isValid() and len(s.Solids())==1 and s.Volume()>0,self.k+' shape')
        validate(abs(s.Volume()-self.solid.Volume())<.001,self.k+' volume')
        box=s.BoundingBox()
        validate(max(abs(u-v) for u,v in zip((box.xlen,box.ylen,box.zlen),(44,29.6,44)))<1e-4,self.k+' size')
        # Locate the actual pocket floor by its positive Z datum in the reopened part.
        floor=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-self.seat)<1.e-5 and abs(f.normalAt().z-1)<1e-5]
        validate(len(floor)==1,self.k+' floor')
        b=floor[0].BoundingBox()
        validate(abs(b.xlen-self.width)<1e-5 and abs(b.ylen-self.span)<1e-5,self.k+' floor axes')
        validate(abs(b.xmin+b.xmax)+abs(b.ymin+b.ymax)<1.e-5,self.k+' centered floor')
        clearance=s.distance(key(0.))
        validate(abs(clearance-.15)<1.e-5,self.k+' through bore')
        return dict(drum=self.k,orientation=self.posture,span_mm=round(b.ylen,4),width_mm=round(b.xlen,4),
                    depth_mm=round(R-b.zmin,4),guide_gap_mm=self.guide,wall_to_flare_z_mm=round(self.h,5),
                    end_land_mm=round(HALF-b.ylen/2,4),key_gap_mm=round(clearance,5),volume_mm3=round(s.Volume(),5))

def build(stamp):
    if (ROOT.parent/'source'/'palette_261229_2333.py').is_file():
        sys.path.insert(0,str(ROOT.parent/'source'))
        from palette_261229_2333 import DRUMS
        for k,v in DIMS.items():validate(v==DRUMS[k],k+' differs from simulation')
    out=ROOT/f'drum_set_{stamp}'
    out.mkdir()
    asm=cq.Assembly(name='Drums')
    drums={k:Drum(k,v) for k,v in DIMS.items()}
    offsets={}
    for i,(k,d) in enumerate(drums.items()):
        offsets[k]=((i-1)*58.,0.,0.) if i<3 else ((i-5)*58.,-54.,0.)
        color=cq.Color(*[v/255 for v in bytes.fromhex(d.color)])
        asm.add(d.make(),name=k,color=color,loc=cq.Location(cq.Vector(*offsets[k])))
    dest=out/f'eight_drums_{stamp}.step'
    asm.export(str(dest))
    actual=cq.Assembly.load(str(dest))
    parts={name.split('/')[-1]:s.moved(loc) for s,name,loc,col in actual}
    validate(set(parts)==set(drums),'Names lost in STEP')
    validate(len(cq.importers.importStep(str(dest)).solids().vals())==8,'STEP solid count')
    gap=min(parts[k].distance(parts[j]) for k,j in combinations(drums,2))
    validate(gap>10,'Spacing')
    logs=[]
    for k,d in drums.items():
        s=parts[k].translate(tuple(-a for a in offsets[k]))
        logs.append(d.inspect(s))
    with (out/f'dimensions_{stamp}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(logs[0]))
        w.writeheader();w.writerows(logs)
    data=dict(solids=len(logs),minimum_spacing_mm=round(gap,6),dimensions=logs)
    with (out/f'checks_{stamp}.json').open('x') as f:json.dump(data,f,indent=2)
    print(dest,data['solids'],data['minimum_spacing_mm'])
if __name__=='__main__':build(datetime.now().strftime('%y%m%d_%H%M'))

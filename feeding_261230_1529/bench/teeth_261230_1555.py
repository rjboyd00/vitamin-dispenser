"""Build the two independent rails from the contact prisms, shift both to a common flat print plane."""
from pathlib import Path
from datetime import datetime
import json,sys
import numpy as np
from scipy.spatial import ConvexHull
import cadquery as cq
import trimesh as tm
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from feed_261230_1530 import shape
class Pair:
    def __init__(self,size):
        self.size=size
        self.pieces=[o for o in shape('vslow15',size) if o['move'] in (1,2)]
        assert len(self.pieces)==10
        self.origin=np.array([0,-70.15,4.2])
    def tooth(self,v):
        def section(start):
            idx=[0,1,5,9,8]
            return cq.Wire.makePolygon([cq.Vector(*v[j+start]) for j in idx],close=True)
        part=cq.Solid.makeLoft([section(0),section(2)],ruled=True)
        assert part.isValid() and abs(part.Volume()-ConvexHull(v).volume)<1e-5
        return part
    def rail(self,m):
        vertices=[np.array(o['vertices'])-self.origin for o in self.pieces if o['move']==m]
        parts=[self.tooth(v) for v in vertices]
        body=parts[0].fuse(*parts[1:]).clean()
        assert body.isValid() and len(body.Solids())==1
        assert abs(body.Volume()-sum(p.Volume() for p in parts))<1e-4
        return body.Solids()[0]
    def export(self,stamp):
        parts=[self.rail(m) for m in (1,2)]
        assert abs(parts[0].distance(parts[1])-2.8)<1e-5
        pair=cq.Compound.makeCompound(parts)
        stem=HERE/f'step_pair_{self.size.lower()}_{stamp}'
        assert not stem.with_suffix('.stl').exists() and not stem.with_suffix('.step').exists()
        for ext in ('.step','.stl'):
            cq.exporters.export(pair,str(stem.with_suffix(ext)))
        cad=cq.importers.importStep(str(stem.with_suffix('.step')))
        assert len(cad.solids().vals())==2 and all(s.isValid() for s in cad.solids().vals())
        mesh=tm.load_mesh(stem.with_suffix('.stl'))
        shells=sorted(mesh.split(only_watertight=False),key=lambda m:m.centroid[0])
        assert len(shells)==2 and all(m.is_volume and m.euler_number==2 for m in shells)
        assert all(abs(m.volume-v.Volume())<.005 for m,v in zip(shells,parts))
        assert abs(shells[1].bounds[0,0]-shells[0].bounds[1,0]-2.8)<1e-5
        mouth=2*abs(self.pieces[0]['vertices'][5][0])
        assert abs(mouth-{'H22':9.10,'H24':10.06}[self.size])<1e-6
        print(stem,mesh.extents,mouth)
        return dict(design='vslow15',name=stem.name,drum=self.size,mouth_mm=mouth,
             slot_mm=2.8,extents_mm=mesh.extents.tolist(),shell_volumes_mm3=[m.volume for m in shells],
             valid_solids=2,teeth_per_side=5,rise_per_pitch_mm=2.2,step_height_mm=2.7)
if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=[Pair(size).export(stamp) for size in ('H22','H24')]
    (HERE/f'pair_checks_{stamp}.json').write_text(json.dumps(out,indent=2))

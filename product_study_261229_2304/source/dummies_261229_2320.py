"""Export inert geometry samples for checking the fit against the exact simulated hulls."""
from profiles_261229_2304 import ROOT, DATA, model, vertices, np
import trimesh
from datetime import datetime
import csv

def export():
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    out=ROOT/'swap'/('test_shapes_'+stamp)
    out.mkdir()
    with (out/f'dimensions_{stamp}.csv').open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['sample','model_id','length_mm','width_mm','thickness_mm','volume_mm3','filename'])
        for i,p in enumerate(DATA,1):
            c=model(p,'rotor')
            h=trimesh.convex.convex_hull(vertices(c)[:,[2,0,1]].copy())
            h.apply_translation([0,0,c['thickness']/2])
            name=f"dummy_{i:02d}_{c['shape']}_{stamp}.stl"
            dest=out/name
            h.export(dest)
            m=trimesh.load_mesh(dest)
            dims=[c[k] for k in ('length','diameter','thickness')]
            assert m.is_volume and m.body_count==1 and np.allclose(m.extents,dims,atol=.00001)
            assert abs(m.bounds[0,2])<.00001
            writer.writerow([i,p,*dims,round(m.volume,6),name])
    print(out)
if __name__=='__main__':export()

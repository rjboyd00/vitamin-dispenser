"""Repartition the exit bridge but hold its exposed shape fixed in an archived wedge."""
from support_261230_1532 import *
from itertools import product
from copy import deepcopy

def repartition(walls):
    bridge=walls['static'][58]
    v=bridge['vertices']
    low,high=[op(p[1] for p in v) for op in [min,max]]
    assert min(p[0] for p in v)==-31 and max(p[0] for p in v)==31
    assert min(p[2] for p in v)==22.6 and max(p[2] for p in v)==24
    # Exit #62 already covers z in [23.2,24] over |x| <= 15 mm for that entire Y interval.
    import numpy as np
    from scipy.spatial import ConvexHull
    hull=ConvexHull(np.array(walls['static'][62]['vertices'])).equations
    corners=np.array(list(product([-15,15],[low,high],[23.2,24.])))
    assert (corners@hull[:,:3].T+hull[:,3]).max() < 1e-6
    bridge['vertices']=list(product([-15,15],[low,high],[22.6,23.2]))
    for sign in [-1,1]:
        wing=deepcopy(bridge)
        wing['vertices']=list(product([sign*15,sign*31],[low,high],[22.6,24]))
        walls['static'].append(wing)

if __name__=='__main__':
    archive=HERE.parent/'input'
    seed,pill,case=SAMPLES[0]
    with (archive/'extended_261230_1447.csv').open() as f:
        saved=[r for r in csv.DictReader(f) if (int(r['seed']),r['pill'],r['case'])==(seed,pill,case)]
    pack,=[x for x in json.loads((archive/'extended_261230_1443.json').read_text())['packs']
           if x['seed']==seed and x['pill']==pill]
    walls=DATA['geometries'][BASE][pack['drum']]
    repartition(walls)
    fields={k:(float if k=='us' else type(v))(saved[0][k]) for k,v in vars(Setting()).items()}
    law=Setting(**fields)
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        model.BIN=Path(d)/'probe'
        model.build()
        changed=run((BASE,pack,'repartitioned',law))
    names='case pill seed turn status drops exited first_lip pinch_ms clean'.split()
    path=HERE/datetime.now().strftime('seam_check_%y%m%d_%H%M.csv')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=names,extrasaction='ignore')
        w.writeheader();w.writerows(saved+changed)
    print(path.read_text())

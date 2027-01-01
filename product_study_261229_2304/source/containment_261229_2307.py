"""Construct pairs of small modeled tablets contained within one oil softgel."""
from profiles_261229_2304 import model,vertices,ROOT,DATA,np,json
from scipy.spatial import ConvexHull
from datetime import datetime
def checks():
    hull=ConvexHull(vertices(model('oil','common')))
    e=hull.equations
    results=[]
    for p in DATA:
        c=model(p,'common')
        v=vertices(c)
        shift=c['length']/2+.1
        both=np.vstack([v+[0,0,z] for z in (-shift,shift)])
        margin=-(both@e[:,:3].T+e[:,3]).max()
        if margin>0:
            results.append(dict(pill=p,axial_shift_mm=shift,pair_gap_mm=.2,minimum_surface_clearance_mm=round(float(margin),5)))
    return results
if __name__=='__main__':
    data=checks()
    p=ROOT/'checks'/datetime.now().strftime('containment_%y%m%d_%H%M.json')
    with p.open('x') as f:json.dump(data,f,indent=2)
    print(p,data)

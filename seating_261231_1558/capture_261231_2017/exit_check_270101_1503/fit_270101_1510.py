"""Ray and guide clearance against the existing guard. Hypothetical optical package."""
from pathlib import Path
import sys,csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'cup_270101_1243'))
from guard_270101_1252 import *
def run():
    _,raw=data()
    frame={str(i):box(*zip(raw[i].min(0),raw[i].max(0)))for i in (56,57,93,119)}
    cup=Cup().parts()['rigid']
    pull=box((-20,84),(-25,25),(-61,-33.50))
    g=guard();g.update(tips())
    fixed={**frame,**g,'cup':cup}
    for z in (-32.,-33.5):
        for y in np.arange(-14,14.1,3.5):
            ray=along_x((-32,32),y,z,.15)
            a=along_x((-38,-32),y,z,.60)
            b=along_x((32,38),y,z,.60)
            cr,name=min((ray.distance(s),n)for n,s in fixed.items())
            ct=min(u.distance(s)for u in (a,b)for s in fixed.values())
            opening=b.intersect(pull).Volume()
            assert cr>.5 and ct>.5 and (opening>1e-5)==(z<-33)
            yield dict(z=z,y=y,nearest=name,ray_margin_mm=cr,tip_margin_mm=ct,
              unloaded_pull_tip_margin_mm=b.distance(pull),tip_pull_overlap_mm3=opening,
              shifted_cup_ray_margin_mm=cup.translate((1.3,1.1,.90)).distance(ray))
if __name__=='__main__':
    rows=list(run())
    with open(D/'fit_270101_1510.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(rows[0],rows[-1])

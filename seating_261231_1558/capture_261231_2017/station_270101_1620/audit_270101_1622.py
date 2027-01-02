"""Nominal static intersection sweep for mechanical layout, volume in cubic mm."""
from station_270101_1621 import *
import itertools
def report(items):
    xyz=np.array([limits(p.shape)for p in items]);out=[];count=0
    pair=0
    for i,j in itertools.combinations(range(len(items)),2):
        a,b=items[i],items[j]
        pair+=1
        if np.any(np.minimum(xyz[i,1],xyz[j,1])-np.maximum(xyz[i,0],xyz[j,0])<1.e-5):continue
        v=a.shape.intersect(b.shape).Volume()
        count+=1
        if v>1.e-5:out.append([a.key,b.key,round(v,5)])
    return dict(all_pairs=pair,narrow=count,overlap=out)
if __name__=='__main__':
    result={k:report(Station(k=='rotary').parts) for k in ('station','rotary')}
    print(result)
    with (ROOT/'intersections_270101_1622.json').open('x')as f:json.dump(result,f,indent=1)

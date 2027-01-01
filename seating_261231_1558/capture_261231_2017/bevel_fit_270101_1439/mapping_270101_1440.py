"""Matched catalog clearance on the intended and coarsened bevels. Flat floor contact."""
import gzip,csv
from collections import Counter
from inserts_270101_1439 import D,np,Rib,TOES,HALF,FLOOR
from oval_270101_1238 import Catalog

def metrics(p,t):
    x,b,_=p.T
    x=np.abs(x-(x.max()+x.min())*.5)
    z=b-b.min()
    projected=min(t.toe+t.slope*z-x)/np.hypot(1,t.slope)
    straight=HALF-max(x)
    return projected,min(projected,straight),min(np.sqrt(22**2-x**2)-z)-FLOOR

def run():
    lib=Catalog()
    with gzip.open(D.parent/'roll_feed_270101_1328/width_270101_1437.csv.gz','rt')as f:
        roster=[r for r in csv.DictReader(f)if r['arm']=='three']
    assert len(roster)==288
    ids=sorted(set(int(r['case'])for r in roster))
    assert len(ids)==32
    data=[]
    for i in ids:
        rows=[r for r in roster if int(r['case'])==i]
        assert len(rows)==9 and len({r['flat_width']for r in rows})==1
        t=float(rows[0]['flat_width'])*.5
        assert t in TOES
        p=lib.vertices(i).astype(float)
        need=next(toe for toe in TOES if metrics(p,Rib(toe,True))[0]>=.16-1e-6)
        assert abs(t-need)<1e-6
        for toe in TOES:
            b=Rib(toe,True);s=Rib(toe,False)
            pb,gb,head=metrics(p,b)
            ps,gs,_=metrics(p,s)
            if toe==t:assert abs(pb-float(rows[0]['centered_slack']))<1e-5
            data.append(dict(case=i,shape=rows[0]['shape'],assigned=toe==t,toe=toe,
                bevel_normal_mm=pb,bevel_min_mm=gb,slope_normal_mm=ps,slope_min_mm=gs,
                loss_mm=gb-gs,flat_headroom_mm=head,axial_clearance_each_mm=(15.305-np.ptp(p[:,2]))/2))
    with (D/'assigned_270101_1440.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    assigned=[r for r in data if r['assigned']]
    for records in [assigned,[r for r in data if r['toe']==3]]:
        print(Counter(r['toe']for r in records))
        for k in ['bevel_min_mm','slope_min_mm']:
            print(k,min((r[k],r['case'])for r in records),sum(r[k]<.16-1e-6 for r in records),[r['case']for r in records if r[k]<0])
        print(max((r['loss_mm'],r['case'])for r in records))
if __name__=='__main__':run()

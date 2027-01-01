"""Calibrated against the same samples, for engineering feasibility only."""
from check_270101_1228 import *
from collections import Counter
from itertools import product
offset=np.array(list(product([-.15,0,.15],repeat=2)))
probes=np.array([[0,22.40],[-3.50,22.25],[3.50,22.25]])
points=(probes[:,None,:]+offset[None,:,:]).reshape(-1,2)
def clearance(geo):
    fixed=[(p['id'],np.array(p['v']))for p in geo if p['b']==0]
    for j,v in fixed:
        mask=hits(v,1,points,-19.201,19.201)
        assert mask.all()if j in [18,19]else not mask.any(),j
    R=max(np.linalg.norm(np.array(z['v'])[:,[0,2]],axis=1).max()for z in geo if z['b']==4)
    assert np.linalg.norm(points,axis=1).min()>R+.20
    assert points[:,1].max()<22.85-.2
def simulate(item,geo):
    rec=item['row']
    if not item['poses']:return dict(case=rec['case'],load=rec['load'],rep=rec['rep'],us=rec['us'],outcome=rec['outcome'])
    row={k:rec[k]for k in ('case','load','rep','us','outcome','exits','gap_160','held','turn_highest','at_turn','seed','pose')}
    v=np.array(next(p['v']for p in geo if p['b']==7))
    history=[]
    for pos in item['poses']:
        poses=np.array(pos)
        a=np.zeros(len(points),bool);radial=False
        for x in poses[7:]:
            vertices=v@Rotation.from_quat(x[[4,5,6,3]]).as_matrix().T+x[:3]
            if vertices[:,2].min()<22 and vertices[:,1].min()<(-2.175 if row['case']=='2074'else 3.825)and vertices[:,1].max()>-12.375:
                if np.max(np.linalg.norm(vertices[:,[0,2]],axis=1))>22:radial=True
            if vertices[:,2].min()<=22.55 and vertices[:,2].max()>=22.10:
                a|=hits(vertices,1,points,-15.2,15.2)
        a=a.reshape(3,9)
        both=bool(poses[5,0]>3.2 and -poses[6,0]>3.2)
        history.append(both and not a[:,4].any())
    row.update(high=int(float(rec['turn_highest']or 0)>22.0),radial=int(radial),jaws_clear=int(both),center=int(a[0,4]),sides=int(a[1:,4].any()),blocked=int(a[:,4].any()),all_offsets=int(a.all(axis=1).any()),any_offset=int(a.any()),permitted=int(history[-1]),stable50=int(all(history)))
    return row
if __name__=='__main__':
    for case,arm in product([2074,9013],['stock','spacer','shelf','inside']):clearance(data(case,arm))
    geos={str(i):data(i,'shelf')for i in (2074,9013)}
    rows=[]
    for name in ('starts_270101_1227.jsonl','extra_270101_1228.jsonl'):
        for line in (D/name).read_text().splitlines():
            item=json.loads(line);rows.append(simulate(item,geos[item['row']['case']]))
    assert len(rows)==160
    with (D/'channels_270101_1229.csv').open('w')as f:
        w=csv.DictWriter(f,fieldnames=list(max(rows,key=len)));w.writeheader();w.writerows(rows)
    live=[r for r in rows if 'high'in r]
    for k in ('center','sides','blocked','all_offsets','any_offset','jaws_clear','permitted','stable50','radial'):
        print(k,Counter((r['high'],r[k])for r in live))
    for k in ('permitted','stable50'):print(k,Counter((r['outcome'],r['exits'])for r in live if r[k]))

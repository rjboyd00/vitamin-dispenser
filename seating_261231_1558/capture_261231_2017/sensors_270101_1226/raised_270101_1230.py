"""Evaluate vertical adjustment and service aperture limits. Opaque convex bodies assumed."""
from witness_270101_1230 import *
zs=[22.35,22.40,22.45,22.50,22.55,22.60,22.65,22.70,22.75,22.80]
pts=np.array([[0.,z]for z in zs]+[[-3.5,22.25],[3.5,22.25]])
allpts=(pts[:,None,:]+offset[None,:,:]).reshape(-1,2)
geos={str(i):data(i,'shelf')for i in (2074,9013)}
values=[];metas=[]
for name in ('starts_270101_1227.jsonl','extra_270101_1228.jsonl'):
 for line in (D/name).read_text().splitlines():
    item=json.loads(line)
    if not item['poses']:continue
    rec=item['row'];geo=geos[rec['case']];v=np.array(next(p['v']for p in geo if p['b']==7))
    blocked=np.zeros(len(allpts),bool)
    for x in np.array(item['poses'][-1])[7:]:
        vertices=v@Rotation.from_quat(x[[4,5,6,3]]).as_matrix().T+x[:3]
        blocked|=hits(vertices,1,allpts,-15.1,15.1)
    values.append(blocked.reshape(-1,len(offset)));metas.append(rec)
high=np.array([float(m['turn_highest']or 0)>22.0 for m in metas])
a=np.array(values)
for k,z in enumerate(zs):
    b=a[:,[k,-1,-2]]
    nominal=b[:,:,4].any(1)
    allhit=b.all(2).any(1);anyhit=b.any((1,2))
    print('z, nominal missed, worst missed, extra, worst extra',z,sum(high&~nominal),sum(high&~allhit),sum(~high&nominal),sum(~high&anyhit))

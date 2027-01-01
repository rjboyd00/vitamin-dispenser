"""Recorded 10 ms transforms. Require agreement with the corresponding archived row."""
from permit_270101_1319 import *
from trace_270101_1212 import mesh
from spacer_270101_1212 import orientation,rotation
import json
def story(o,cls,log):
    i=7084
    t=make_trial((i,'solo',2,62.5,1),o,new_panel(),121000000,cls)
    r=t.trial()
    with gzip.open(here/log,'rt')as f:
        q,=[z for z in csv.DictReader(f)if z['arm']==o.name and z['seed']==str(r['seed'])]
    assert set(q)==set(r)
    for k,v in r.items():assert str(v if v is not None else '')==q[k],k
    s=t.s;m=s.model;d=s.data
    x=t.arrays[0]
    parts=[]
    for j in range(m.ngeom):
        g=m.geom(j);b=int(g.bodyid[0])
        if b>=2 or j in (21,22,23,108,109):
            parts.append(dict(j=j,b=b,name=g.name,xyz=mesh(m,j).tolist()))
    poses=[];ang=[]
    for angles in x:
        d.qpos[:]=angles;mj.mj_forward(m,d)
        poses.append(np.column_stack((d.xpos,d.xquat)).tolist())
        ang.append(orientation(s.cases[0],rotation(angles[-4:])))
    print(q['pose'],r['turn'],r['angle'],q['lower_s'],ang[r['turn']-2:r['turn']+1])
    return dict(poses=poses,parts=parts,meta=q,angles=ang)
if __name__=='__main__':
    runs=[story(stock,Dual,'transfer_270101_1315.csv.gz'),story(guarded,Local,'local_270101_1319.csv.gz')]
    assert np.allclose(runs[0]['poses'][:111],runs[1]['poses'][:111])
    with gzip.open(here/'frames_270101_1321.json.gz','xt')as f:json.dump(runs,f,separators=(',',':'))


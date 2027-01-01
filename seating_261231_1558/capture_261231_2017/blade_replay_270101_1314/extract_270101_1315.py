"""Extract MuJoCo poses and contact snapshots. Every archived field must agree first."""
from pathlib import Path
import sys,csv,gzip,json
import numpy as np
D=Path(__file__).resolve().parent
B=D.parent/'landing_270101_1307'
sys.path.insert(0,str(B))
import stop_270101_1312 as p
from trace_270101_1212 import mesh
from spacer_270101_1212 import orientation,rotation
def extract(opt):
    tr=p.session((7128,'last2',0,62.5,1),opt)
    r=tr.trial()
    with gzip.open(B/'stop_270101_1312.csv.gz','rt')as f:
        ref,=[x for x in csv.DictReader(f)if x['arm']==opt.name and x['pose']=='df4eb09d97b9bcb3']
    assert set(ref)==set(r)
    for k,z in r.items():assert str(z if z is not None else '')==ref[k],k
    s=tr.s;m=s.model;d=s.data
    x,st,ev,status=tr.arrays
    parts=[]
    for j in range(m.ngeom):
        g=m.geom(j);v=mesh(m,j);b=int(g.bodyid[0])
        if b>=2 or j in (21,22,23)or j in (111-3*(not opt.stop),112-3*(not opt.stop)):
            parts.append(dict(j=j,b=b,name=g.name,xyz=v.tolist()))
    poses=[];contacts=[]
    for k,q in enumerate(x):
        d.qpos[:]=q;p.mj.mj_forward(m,d)
        poses.append(np.column_stack((d.xpos,d.xquat)).tolist())
        if opt.stop:
            for c in d.contact:
                ids=list(m.geom_bodyid[c.geom])
                if 7 in ids and max(ids)>=8:
                    contacts.append([k,int(max(ids)-8),c.pos.tolist(),float(-c.dist)])
    if opt.stop:print('contact count',len(contacts),'first',contacts[:1],'last',contacts[-1:])
    print(opt.name,r['pose'],len(r),r['turn'],r['outcome'],r['pos_at_drop'],r['lower_s'],r['exit_mask'],r['blocked'])
    if not opt.stop:
        for k in range(131,134):
            mat=rotation(x[k,-4:])
            print('angle',k,orientation(s.cases[1],mat))
    return dict(poses=poses,contacts=contacts,parts=parts,meta=ref,angle=x[:,4].tolist(),jaw=x[:,5].tolist())
if __name__=='__main__':
    runs=[extract(opt)for opt in (p.timed,p.finger)]
    assert runs[0]['poses'][0][-2:]==runs[1]['poses'][0][-2:]
    with gzip.open(D/'poses_270101_1315.json.gz','xt')as f:json.dump(runs,f,separators=(',',':'))


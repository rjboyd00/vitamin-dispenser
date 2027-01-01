"""Reproduce one oval double and vary only the integrator step."""
from interlock_270101_1229 import *
from trace_270101_1212 import mesh
import json
def generate(us):
    s=Study(7962,'pile','shelf',us);tr=Trial(s,7962,'pile',3,us,1);row=tr.inspect(signal)
    x,st,ev,status=tr.arrays
    if us==62.5:
        ref=next(x for x in csv.DictReader(gzip.open(D/'screen_270101_1229.csv.gz','rt'))if x['arm']=='signal'and x['case']=='7962'and x['load']=='pile'and x['rep']=='3')
        assert set(ref)==set(row)
        assert all(str(v if v is not None else '')==ref[k]for k,v in row.items())
    cross=st[7+s.n:7+2*s.n].tolist();m=s.model
    print(us,s.pocket,s.face,cross,{k:row[k]for k in ('outcome','turn','seen','attempt','beam_turn','gap_turn','pinch_flag','overlap_flag','max_overlap_mm','exits')},flush=True)
    frames=[]
    for u in x:
        s.data.qpos[:]=u;mj.mj_kinematics(m,s.data)
        frames.append(np.column_stack((s.data.xpos,s.data.xquat)).round(8).tolist())
    assert np.allclose(np.array(frames)[:,-5:,:3],x[:,-35:].reshape(len(x),5,7)[:,:,:3],atol=5.1e-9,rtol=0)
    info=dict(meta=row,frames=frames,cross=cross,ev=ev[:len(x)].tolist(),pocket=s.pocket,face=s.face)
    if us==62.5:
        info['parts']=[dict(id=j,b=int(m.geom(j).bodyid[0]),kind=int(m.geom(j).type[0]),v=mesh(m,j).round(7).tolist())for j in range(m.ngeom)]
    with gzip.open(D/f'oval_{int(us*100)}_270101_1235.json.gz','wt')as f:json.dump(info,f,default=lambda x:x.item(),allow_nan=False,separators=(',',':'))
if __name__=='__main__':
    for u in (62.5,125,31.25):generate(u)

"""Archive the same teardrop pair in three fixtures with the 8 mm shaft installed."""
from guard_270101_1251 import *
from trace_270101_1212 import mesh
import json
def extract(cls):
    s=fixture(12717,'last2',0,62.5,cls)
    tr=Inspect(s,12717,'last2',0,62.5,1)
    row=tr.inspect(three)
    ref=next(r for r in csv.DictReader(gzip.open(D/'leak_270101_1251.csv.gz','rt'))
        if r['case']=='12717' and r['load']=='last2'and r['us']=='62.5'and r['rep']=='0'and r['hardware']==cls.__name__)
    assert set(row)<=set(ref) and set(row)>={'prefix','pose','lower_s','outcome','below_stairs','success','turn','end'}
    for k,v in row.items():assert str(v if v is not None else '')==ref[k],(k,v,ref[k])
    x,st,ev,status=tr.arrays;m=s.model;d=s.data;parts=[]
    for j in range(m.ngeom):
        g=m.geom(j);v=mesh(m,j)
        parts.append(dict(id=j,name=g.name,body=int(g.bodyid[0]),xyz=v.round(6).tolist(),kind=int(g.type[0])))
    frames=[]
    for u in x:
        d.qpos[:]=u;mj.mj_kinematics(m,d)
        frames.append(np.column_stack((d.xpos,d.xquat)).round(7).tolist())
    assert np.allclose(np.array(frames)[:,-2:,:3],x[:,-14:].reshape(len(x),2,7)[:,:,:3],atol=5.1e-8,rtol=0)
    assert int(row['end'])==len(frames)-1
    print(cls.__name__,row['turn'],row['lower_s'],row['max_overlap_mm'],row['opposing_ms'],row['below_first'],row['outcome'],row['lower_x'])
    return dict(parts=parts,frames=frames,meta=row,ev=ev[:len(x)].tolist())
if __name__=='__main__':
    result=[extract(c)for c in (Shaft,Guarded,Center)]
    assert all(r['frames'][0]==result[0]['frames'][0]for r in result)
    with gzip.open(D/'story_270101_1253.json.gz','xt')as f:json.dump(result,f,default=lambda x:x.item(),separators=(',',':'),allow_nan=False)

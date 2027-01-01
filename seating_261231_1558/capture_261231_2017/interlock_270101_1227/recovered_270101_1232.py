"""Exact replay from the two matched controllers. Archive every 10 ms of joint and sensor history."""
from interlock_270101_1229 import *
from trace_270101_1212 import mesh
import json,collections
def extract(s,tr,arm,reference):
    row=tr.inspect(arm);x,st,ev,status=tr.arrays
    assert set(row)==set(reference)
    for k,v in row.items():assert str(v if v is not None else '')==reference[k],(k,v,reference[k])
    m=s.model;d=s.data
    parts=[]
    for j in range(m.ngeom):
        g=m.geom(j);v=mesh(m,j)
        parts.append(dict(id=j,name=g.name,body=int(g.bodyid[0]),xyz=v.round(6).tolist(),kind=int(g.type[0])))
    frames=[]
    for u in x:
        d.qpos[:]=u;mj.mj_kinematics(m,d)
        frames.append(np.column_stack((d.xpos,d.xquat)).round(7).tolist())
    assert np.allclose(np.array(frames)[:,-5:,:3],x[:,-35:].reshape(len(x),5,7)[:,:,:3],atol=5.1e-8,rtol=0)
    assert int(row['end'])==len(frames)-1
    cross=st[7+s.n:7+2*s.n].tolist()
    assert sum(t>0 for t in cross)==int(row['exits'])
    print(arm.name,'seen, delay, check, turn, end, cross, gap, outcome',*[row[k]for k in ('seen','delay','first','turn','end')],cross,row['gap_turn'],row['outcome'])
    for k in np.where(ev[:,5]>0)[0]:
        j=k-int(row['delay'])
        print(k,'actual',ev[k,:2], 'observed beam,closed',ev[j-2:j+1][:,[2,4]],'turn retry',ev[k,6:8])
    return dict(parts=parts,frames=frames,meta=row,ev=ev[:len(x)].tolist(),cross=cross)
if __name__=='__main__':
    rows=list(csv.DictReader(gzip.open(D/'recovery_270101_1229.csv.gz','rt')))
    originals={r['arm']:r for r in rows if r['case']=='2074'and r['load']=='pile'and r['rep']=='20'}
    r=originals['signal'];s=Study(2074,'pile','shelf',62.5);tr=Trial(s,2074,'pile',20,62.5,1)
    print(collections.Counter((r['unresolved'],r['success'])for r in rows if r['arm']=='signal'and int(r['attempt'])>0))
    result=[extract(s,tr,arm,originals[arm.name])for arm in (legacy,signal)]
    a,b=result
    assert a['frames'][0]==b['frames'][0]and a['parts']==b['parts']and a['meta']['pose']==b['meta']['pose']
    with gzip.open(D/'recovered_270101_1232.json.gz','wt')as f:json.dump(result,f,default=lambda x:x.item(),separators=(',',':'),allow_nan=False)

from check_270101_1217 import *
from trace_270101_1212 import mesh
import gzip,json,csv
D=Path(__file__).resolve().parent
with gzip.open(D/'check_625_270101_1217.csv.gz','rt')as f:
 archive={int(x['rep']):x for x in csv.DictReader(f)if x['case']=='2074'and x['arm']=='shelf'and x['load']=='pile'}
records=[]
for rep in [4,7,13]:
 s=Study(2074,'pile','shelf',62.5)
 rng=seed(2074,'pile',rep)
 log.rows=[]
 code,t,stats=Scene.motion(s,rng,'pile',stride=80)
 row=archive[rep]
 assert code==0 and len(t)==533
 m=s.model;d=s.data
 r=decode(score(s,code,t[::2],stats))
 assert int(row['seed'])==rng and all(str(v if v is not None else '')==row[k]for k,v in r.items()),[(k,v,row[k])for k,v in r.items()if str(v)!=row[k]]
 parts=[]
 for j in range(m.ngeom):
    g=m.geom(j);v=mesh(m,j)
    parts.append(dict(id=j,name=g.name,body=int(g.bodyid[0]),xyz=v.round(6).tolist(),kind=int(g.type[0])))
    if rep==4 and g.bodyid[0]==4:print(j,v.min(0).round(3),v.max(0).round(3))
 frames=[]
 for u in t:
    d.qpos[:]=u;mj.mj_kinematics(m,d)
    frames.append(np.column_stack((d.xpos,d.xquat)).round(7).tolist())
 assert np.allclose(np.array(frames)[:,-5:,:3],t[:,-35:].reshape(len(t),5,7)[:,:,:3],rtol=0,atol=5.1e-8)
 gap=10.1+frames[320][6][0]-frames[320][5][0]
 assert abs(gap-float(row['gap_160']))<=.00051
 print(rep,gap,row['outcome'],row['exits'],row['max_overlap_mm'],row['end_deg'],row['turn_highest'],np.array(frames[320])[-5:,:3].round(2))
 records.append(dict(meta=row,frames=frames,parts=parts))
with gzip.open(D/'shelf_trace_270101_1221.json.gz','wt')as f:json.dump(records,f,separators=(',',':'),allow_nan=False)

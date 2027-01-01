"""Additional restrained positions and forensic replay of the early bypass."""
from catches_270101_1245 import *
from trace_270101_1212 import mesh
def trace():
    s=Study(12717,'pile','shelf',62.5)
    tr=Trial(s,12717,'pile',1,62.5,1)
    x,st,status,hit,code=observe(s,tr,'soft',variants)
    np.savez_compressed(D/'early_12717_270101_1249.npz',x=x,hit=hit,vertices=s.vs[0])
    m=s.model;d=s.data
    with open(D/'geometry_270101_1249.csv','w') as out:
        writer=csv.writer(out);writer.writerow(['id','body','lo_x','lo_y','lo_z','hi_x','hi_y','hi_z'])
        for i in range(m.ngeom):
            v=mesh(m,i);b=m.geom(i).bodyid[0]
            writer.writerow([i,m.body(b).name,*v.min(axis=0).round(4),*v.max(axis=0).round(4)])
    j=hit[:,11].argmax()
    j=int(np.argmin(np.where(hit[:,11]>0,hit[:,11],np.inf)))
    assert hit[j,11]==.79375
    with open(D/'route_270101_1249.csv','w') as out:
        writer=csv.writer(out);writer.writerow(['ms','body','x','y','z','lo_x','lo_y','lo_z','hi_x','hi_y','hi_z','contacts'])
        for t,q in enumerate(x[:817]):
            d.qpos[:]=q;mj.mj_forward(m,d)
            u=q[-7*s.n:].reshape(-1,7)[j];mat=np.empty(9);mj.mju_quat2Mat(mat,u[3:]);v=s.vs[j]@mat.reshape(3,3).T+u[:3]
            gid=m.geom('geom'+str(j)).id
            other=[int(a.geom[0]+a.geom[1]-gid) for a in d.contact if gid in a.geom]
            writer.writerow([t,j,*u[:3].round(3),*v.min(axis=0).round(3),*v.max(axis=0).round(3),'|'.join(map(str,sorted(set(other))))])
def task(r):
    poses={'free':variants['free']}
    for j in (-1,1):
        for k in (-1,1):
            poses[f'seat_{j}_{k}']=(.4*j,.4*k,58,.70)
        poses[f'limit_{j}']=(1.30,1.10*j,56.50,.70)
        poses[f'permit_{j}']=(1.30,1.10*j,57.10,.70)
    return trial(r,poses,'270101_1249','corner')
if __name__=='__main__':
    rows=[q for q in csv.DictReader(gzip.open(B/'screen_270101_1229.csv.gz','rt')) if q['arm']=='signal' and
        (int(q['case']),q['load'],int(q['rep'])) in [(12717,'pile',1),(7962,'pile',3),(12567,'solo',2),(9013,'pile',2),(12541,'last2',2),(2074,'solo',0)]]
    rows.sort(key=lambda r:(int(r['case']) not in (12717,7962),r['load']))
    with ThreadPoolExecutor(3) as pool,open(D/'corners_270101_1249.csv','w') as out:
        future=pool.submit(trace)
        writer=None
        for data in pool.map(task,rows):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(data[0]));writer.writeheader()
            writer.writerows(data);out.flush()
        future.result()

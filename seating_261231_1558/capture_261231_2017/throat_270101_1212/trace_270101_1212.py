"""Record sampled world transformations from the two branch models."""
from pathlib import Path
import gzip,sys,json,itertools
import numpy as np,mujoco as mj
D=Path(__file__).resolve().parent
from spacer_270101_1212 import make
sys.path.insert(0,str(D.parents[1]/'flow'))
from plan_261231_1622 import seed,score,rotation,decode
def mesh(m,j):
    g=m.geom(j)
    if g.type[0]==7:
        h=int(g.dataid[0]);a=m.mesh_vertadr[h]
        v=m.mesh_vert[a:a+m.mesh_vertnum[h]].astype('float64')
    elif g.type[0]==6:v=g.size*np.array(list(itertools.product([-1.,1.],repeat=3)))
    elif g.type[0]==5:
        angle=np.arange(60)*np.pi/30
        v=np.array([[g.size[0]*np.cos(t),g.size[0]*np.sin(t),z*g.size[1]]for z in (-1,1)for t in angle])
    else:raise ValueError(g.type)
    return v@rotation(g.quat).T+g.pos
def trial(tag,rep,us):
    q=make(2074,'pile',tag,us)
    rng=seed(2074,'pile',rep);stride=round(.005/q.dt)
    assert abs(stride*q.dt-.005)<1e-10
    code,tr,st=q.motion(rng,'pile',stride=stride)
    cross=st[7+q.n:7+2*q.n].tolist()
    print(tag,rep,us,code,len(tr),cross,flush=True)
    summary=decode(score(q,code,tr[::2],st));print(summary,flush=True)
    if code or summary['outcome']=='numerical':return
    m=q.model;d=q.data
    parts=[]
    for j in range(m.ngeom):
        g=m.geom(j);v=mesh(m,j)
        parts.append(dict(id=j,name=g.name,body=int(g.bodyid[0]),xyz=v.round(6).tolist(),kind=int(g.type[0])))
    t=[]
    for row in tr:
        d.qpos[:]=row;mj.mj_kinematics(m,d)
        t.append(np.column_stack((d.xpos,d.xquat)).round(7).tolist())
    assert len(t)==533 and np.allclose(np.array(t)[:,-5:,:3],tr[:,-35:].reshape(len(t),5,7)[:,:,:3],atol=5.1e-8,rtol=0)
    return dict(parts=parts,seed=rng,rep=rep,us=us,tag=tag,summary=summary,frames=t,cross=cross)
if __name__=='__main__':
    rep=int(sys.argv[1]);us=float(sys.argv[2]);runs=[trial(tag,rep,us)for tag in ['stock','spacer']]
    if all(runs):
        assert runs[0]['frames'][0][-5:]==runs[1]['frames'][0][-5:]
        with gzip.open(D/f'trace_{rep}_{us:g}_270101_1212.json.gz','wt')as f:json.dump(runs,f,separators=(',',':'))

"""Compile actual Center hardware, store the rigid geometry at zero displacement. No integration."""
from pathlib import Path
import sys,os,itertools,json
D=Path(__file__).resolve().parent
os.environ['TMPDIR']=str(D)
sys.path.insert(0,str(D.parent/'clutch_270101_1243'))
from guard_270101_1251 import Center,np,mj
CORNERS=np.array(list(itertools.product((-1.,1.),repeat=3)))

def snapshot(case):
    s=Center(case,'solo','shelf',62.5)
    m,d=s.model,s.data
    mj.mj_forward(m,d)
    assert s.design.drive()[:6]==[0,18,-1,115,2.7,1.25]
    assert not set(['hl','hr'])&{m.joint(j).name for j in range(m.njnt)}
    rows=[]
    for g in range(m.ngeom):
        body=m.geom_bodyid[g]
        if body>=m.nbody-s.n:continue
        j=m.body_jntadr[body]
        move='fixed'if j<0 else m.joint(j).name
        c=d.geom_xpos[g]
        R=d.geom_xmat[g].reshape(3,3)
        tag=m.geom(g).name
        typ=int(m.geom_type[g])
        if typ==7:
            idx=m.geom_dataid[g]
            t=m.mesh_vertadr[idx]
            v=m.mesh_vert[t:t+m.mesh_vertnum[idx]]@R.T+c
            tag=tag or m.mesh(idx).name
        elif typ==6:v=(CORNERS*m.geom_size[g])@R.T+c
        elif typ==5:
            assert move=='drum'
            # AABB only for these cylinders. Actual rotating assembly is treated as separated by Y.
            v=(CORNERS*m.geom_size[g,[0,0,1]])@R.T+c
        else:raise ValueError(typ)
        assert m.geom_contype[g]==2 and m.geom_conaffinity[g]==1
        rows.append(dict(id=g,name=tag,move=move,kind=typ,points=v.tolist()))
    return rows
if __name__=='__main__':
    rows=snapshot(7962)
    for x in rows:
        p=np.array(x['points'])
        if x['move']=='fixed'and p[:,1].min()>-12:continue
        print(x['id'],x['move'],x['name'],*(round(float(u),3)for u in (*p.min(0),*p.max(0))))
    for case in (2074,9013):
        orig=snapshot(case)
        for mov in ['ly','ry']:
            assert [r['points']for r in orig if r['move']==mov]==[r['points']for r in rows if r['move']==mov]
        for row in rows:
            if row['move']=='fixed'and np.min(np.array(row['points'])[:,1])<-13:
                assert row['points']==orig[row['id']]['points']
    with (D/'center_270101_1448.json').open('x')as f:json.dump(rows,f)

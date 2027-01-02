"""Extract the open saddle geometry at both extremes of the holdback."""
import itertools
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'clearance_270101_1532'))
import audit_270101_1532 as a

def extract():
    opt=a.replace(a.guarded,mode=a.immediate.parked,name=a.immediate.name,after=14)
    q=a.make_trial((8178,'pile',0,62.5,1),opt,{8178:a.shaped(a.Narrow,a.immediate)},438000000,a.partial(a.Motion,profile=a.immediate,face=a.ref))
    m=q.s.model;d=q.s.data
    np=a.np;mj=a.mj
    print(q.s.pocket,q.s.face)
    for stroke in (0.,3.4):
        for name in ['gl','gr']:d.joint(name).qpos[0]=stroke
        d.joint('drum').qpos[0]=0.
        mj.mj_forward(m,d)
        for j in range(m.ngeom-q.s.n):
            body=m.geom_bodyid[j]
            if stroke>0 and body not in (5,6):continue
            if m.geom_type[j]==mj.mjtGeom.mjGEOM_BOX:
                v=np.array(list(itertools.product(*[(-r,r)for r in m.geom_size[j]])))
            elif m.geom_type[j]==mj.mjtGeom.mjGEOM_MESH:
                u=m.geom_dataid[j];st=m.mesh_vertadr[u];v=m.mesh_vert[st:st+m.mesh_vertnum[u]]
            elif m.geom_type[j]==mj.mjtGeom.mjGEOM_CYLINDER:
                r,h,_=m.geom_size[j]
                assert abs(abs(d.geom_xmat[j].reshape(3,3)[1,2])-1)<1e-8
                # Include the four exact quadrant extrema for Y-aligned end caps.
                v=np.array([(r*np.cos(t),r*np.sin(t),z)for z in (-h,h)for t in np.arange(120)*np.pi/60])
            else:raise ValueError(j)
            pts=v@d.geom_xmat[j].reshape(3,3).T+d.geom_xpos[j]
            yield j,body,m.geom_dataid[j],stroke,pts
if __name__=='__main__':
    rows={f"g{j}_{b}_{mid}_{int(s*10)}":p for j,b,mid,s,p in extract()}
    assert len(rows)==161
    with (ROOT/'reference_270101_1600.npz').open('xb') as f:
        a.np.savez_compressed(f,**rows)

"""Extract original support geometry at both ends of travel. The mathematical stop is not additional hardware."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'clearance_270101_1532'))
from audit_270101_1532 import *
if __name__=='__main__':
    opt=replace(guarded,mode=immediate.parked,name=immediate.name,after=14)
    t=make_trial((8178,'pile',0,62.5,1),opt,{8178:shaped(Narrow,immediate)},438000000,partial(Motion,profile=immediate,face=ref))
    m=t.s.model;d=t.s.data
    print(t.settings(t.opt.control()))
    print(m.ngeom,m.nbody)
    result={}
    for stroke in (0.,3.4):
        for name in ['gl','gr']:d.joint(name).qpos[0]=stroke
        mj.mj_forward(m,d)
        for j in range(m.ngeom-t.s.n):
            if m.geom_bodyid[j]!=0 and m.geom_bodyid[j] not in (5,6):continue
            v=np.empty((8,3))
            if m.geom_type[j]==mj.mjtGeom.mjGEOM_BOX:
                import itertools
                v=np.array(list(itertools.product(*[(-r,r)for r in m.geom_size[j]])))
            elif m.geom_type[j]==mj.mjtGeom.mjGEOM_MESH:
                u=m.geom_dataid[j];st=m.mesh_vertadr[u];v=m.mesh_vert[st:st+m.mesh_vertnum[u]]
            else:continue
            pts=v@d.geom_xmat[j].reshape(3,3).T+d.geom_xpos[j]
            lo=pts.min(axis=0);hi=pts.max(axis=0)
            if m.geom_bodyid[j] in (5,6)or (np.max(abs(pts[:,0]))>31.1 and lo[2]<25 and hi[2]>22 and lo[1]<18 and hi[1]>-18):
                print(stroke,j,m.geom_bodyid[j],lo.round(4),hi.round(4));result[str(stroke)+'_'+str(j)]=pts
    with open(HERE/'solids_270101_1533.npz','xb')as f:np.savez_compressed(f,**result)

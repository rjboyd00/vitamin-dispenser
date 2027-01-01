"""Rigid fit witness for four 9 x 3.6 mm tablet models, separate from simulated trajectories."""
from plan_261231_1622 import *
from datetime import datetime
import itertools,csv
def witness():
    lib=catalog()
    scene=Scene(baseline,[lib.cases[2074]]*4,lib)
    m,d=scene.model,scene.data
    pills=[m.geom('geom'+str(i)).id for i in range(4)]
    hardware=[i for i in range(m.ngeom) if i not in pills]
    centers=np.array([[0,y,z] for y,z in itertools.product([-5.2,5.2],[15.50,19.42])])
    setup=np.array([2**-.5,-2**-.5,0.,0.])
    v=scene.vs[0]@rotation(setup).T
    p=np.vstack([v+u for u in centers])
    clear_r=22-np.linalg.norm(p[:,[0,2]],axis=1).max()
    clear_y=12.375-abs(p[:,1]).max()
    assert clear_r>.25 and clear_y>.25
    for degree in range(181):
        t=math.radians(degree)
        rot=np.array([math.cos(t/2),0.,math.sin(t/2),0.])
        q=d.qpos[-28:].reshape(4,7)
        q[:,:3]=centers@rotation(rot).T
        qq=np.empty(4);mj.mju_mulQuat(qq,rot,setup)
        q[:,3:]=qq
        d.qpos[m.joint('drum').qposadr[0]]=t
        for label in ['gl','gr']:d.qpos[m.joint(label).qposadr[0]]=3.4
        mj.mj_forward(m,d)
        assert d.ncon==0
        gap=min(mj.mj_geomDistance(m,d,j,k,1.,None) for j in pills for k in hardware)
        pair=min(mj.mj_geomDistance(m,d,j,k,1.,None) for j,k in itertools.combinations(pills,2))
        assert min(gap,pair)>.25
        yield dict(deg=degree,hardware_mm=gap,pair_mm=pair,radial_mm=clear_r,axial_mm=clear_y)
if __name__=='__main__':
    rows=list(witness())
    path=HERE/('four_fit_'+datetime.now().strftime('%y%m%d_%H%M')+'.csv')
    with path.open('x')as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
    print(path,{k:min(r[k]for r in rows) for k in rows[0]})

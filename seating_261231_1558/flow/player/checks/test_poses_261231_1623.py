from pathlib import Path
import sys
import json
import numpy as np
import mujoco as mj

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from fixture_261231_1615 import Scene,Design,Catalog,STEP,HOP,ENDS,GATES,LOADS
from player.poses_261231_1617 import movie

def rotation(q):
    a=np.empty(9)
    mj.mju_quat2Mat(a,np.asarray(q,dtype=float)/np.linalg.norm(q))
    return a.reshape(3,3)

def verify(scene,rec):
    saved=scene.data.qpos.copy()
    result=movie(scene,rec)
    assert np.array_equal(saved,scene.data.qpos)
    assert len(result['frames'])==len(rec)
    m=scene.model;data=mj.MjData(m)
    worst=0.
    for k in [0,len(rec)//2,len(rec)-1]:
        data.qpos[:]=rec[k]
        mj.mj_forward(m,data)
        q=np.asarray(result['frames'][k])
        for part in result['parts']:
            g=part['geom'];b=part['body']
            v=np.array(part['v']).reshape(-1,3)
            f=np.array(part['f']).reshape(-1,3)
            assert f.min()>=0 and f.max()<len(v)
            world=v@rotation(q[b,3:]).T+q[b,:3]
            local=(world-data.geom_xpos[g])@data.geom_xmat[g].reshape((3,3))
            kind=mj.mjtGeom(int(m.geom_type[g]))
            if kind==mj.mjtGeom.mjGEOM_MESH:
                handle=m.geom_dataid[g];i=m.mesh_vertadr[handle]
                error=abs(m.mesh_vert[i:i+m.mesh_vertnum[handle]]-local).max()
            elif kind==mj.mjtGeom.mjGEOM_BOX:error=abs(abs(local)-m.geom_size[g]).max()
            elif kind==mj.mjtGeom.mjGEOM_CYLINDER:
                error=abs(abs(local[:,2])-m.geom_size[g,1]).max()
            else:
                local[:,2]-=np.clip(local[:,2],-m.geom_size[g,1],m.geom_size[g,1])
                error=abs(np.linalg.norm(local,axis=1)-m.geom_size[g,0]).max()
            worst=max(error,worst)
    assert worst<3e-6,(scene.design,worst)
    return result,worst
if __name__=='__main__':
    lib=Catalog(extended=True)
    cases=[{k:p[k] for k in ('case_id','label','shape','length_mm','width_mm','thickness_mm','mass_g','id')} for p in lib.cases]
    designs=[Design('hopper',hopper=h) for h in HOP]+[Design('stairs',stair=s) for s in STEP]+[Design('drum',gate=g,end=e) for g in GATES for e in ENDS]+[Design('drum',end='matched'),Design('line',hopper='wing'),Design('line',gate='spring'),Design('line',end='matched'),Design('line',hopper='channels',gate='rigid')]
    names=[d.name for d in designs]
    cat=dict(cases=cases,designs=names,loads=LOADS,rounds=3)
    print('Cases',len(cases),'designs',len(designs),flush=True)
    (HERE/'catalog_261231_1623.json').write_text(json.dumps(cat,allow_nan=False))
    errs=[];failed=[]
    for i,d in enumerate(designs):
        seed=51690
        selected=[lib.cases[12519]]*5 if d.module=='line' else [lib.cases[n] for n in [12519,0,8000]]
        scene=Scene(d,selected,lib)
        code,rec,stats=scene.motion(seed,'pile')
        if code:
            failed.append(d.name)
            continue
        out,e=verify(scene,rec);errs.append(e)
        if d.module=='line' or d.name in ['hopper_brush','stairs_reverse','drum_matched_bare']:
            (HERE/(d.name+'_261231_1623.json')).write_text(json.dumps(dict(movie=out,result={'seed':seed},saved=True),allow_nan=False))
    print('Validated',len(errs),'largest vertex error',max(errs),'mm','solver failures',failed)

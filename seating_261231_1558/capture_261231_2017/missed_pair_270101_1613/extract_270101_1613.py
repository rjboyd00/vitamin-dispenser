"""Extract world-space collision geometry and its exact sampled body poses from two 3D replays."""
from compare_270101_1605 import Paired, evaluate, options, mj
from pathlib import Path
import numpy as np, json
D=Path(__file__).resolve().parent
job=(7413,'pile',2,62.5,1)
def extract(opt):
    q=Paired(job,opt,off=645300000)
    r=evaluate(q)
    x=q.arrays[0].copy()
    m=q.s.model
    d=mj.MjData(m)
    assert r['code']==0 and not r['screen'] and not r['one'] and r['holes']==2 and r['ids']=='1|3'
    assert r['interlock']==(opt.name=='park') and r['seed']==678011698
    r['crossings']=q.arrays[-1][23:38].reshape(5,3).tolist()
    parts={}
    pose=[]
    for k,state in enumerate(x):
        d.qpos[:]=state
        mj.mj_forward(m,d)
        assert np.allclose(d.xpos[7:],state[-35:].reshape(5,7)[:,:3],atol=1.e-8)
        pose.append(np.column_stack((d.xpos,d.xquat)))
        if k:continue
        for i in range(m.ngeom):
            b=int(m.geom_bodyid[i]); j=int(m.geom_dataid[i])
            if not(b>=2 or j in (2,3,80,82,102) or opt.ms and i in (116,117,121,122)):continue
            if j<0:
                if m.geom_type[i]!=6:continue
                v=m.geom_size[i]*np.array(np.meshgrid(*[[-1,1]]*3)).reshape(3,-1).T
            else:
                v=m.mesh_vert[m.mesh_vertadr[j]:m.mesh_vertadr[j]+m.mesh_vertnum[j]].astype(float)
            R=np.empty(9);mj.mju_quat2Mat(R,m.geom_quat[i])
            v=v@R.reshape(3,3).T+m.geom_pos[i]
            assert np.allclose(v@d.xmat[b].reshape(3,3).T+d.xpos[b], (v-m.geom_pos[i])@R.reshape(3,3)@d.geom_xmat[i].reshape(3,3).T+d.geom_xpos[i])
            parts[f'p_{i}_{b}_{j}']=v
    return x,np.array(pose),r,parts
if __name__=='__main__':
    results=[]
    for opt in options[1:3]:
        x,pose,r,parts=extract(opt)
        results.append(r)
        with (D/(opt.name+'_270101_1613.npz')).open('xb') as f:
            np.savez_compressed(f,states=x,pose=pose,report=json.dumps(r,default=lambda v:v.item()),**parts)
        print(opt.name,len(x),r['tick'],r['exit_s'],r['screen'])
    for key in 'pose launch signals out_y out_z tick seed'.split():
        assert results[0][key]==results[1][key],key


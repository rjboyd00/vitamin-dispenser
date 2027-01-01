"""Regenerate matched traces with the active trial class and check the archived records."""
from pathlib import Path
from datetime import datetime
import argparse,csv,json,sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'source'))
from hoist_261230_0137 import HoistTrial
from trial_261229_2305 import orientations
from loading_261230_0027 import CheckedBottle,mj

class Replay(HoistTrial):
    def save(self):
        q=self.s.q
        joints=4 if self.cfg['stop']=='hoist' else 3
        assert self.d.qpos.size==joints+7*len(q)
        self.frames.append((float(self.d.time),self.d.qpos[:joints].copy(),q[:,:3].copy(),orientations(q)))

    def solids(self,q):
        """Derive endpoints from the actual body transforms, cross-check against slider travel."""
        out=np.zeros((len(q),2,2,3))
        scratch=mj.MjData(self.m)
        for j,tool in enumerate(self.cfg.get('tools',[None,None])):
            if not tool: continue
            body=self.m.jnt_bodyid[j+1]
            geom,=np.flatnonzero(self.m.geom_bodyid==body)
            assert self.m.geom_type[geom]==mj.mjtGeom.mjGEOM_CAPSULE
            r,h=self.m.geom_size[geom,:2]
            assert np.isclose(r,tool['radius'])
            mat=np.empty(9)
            mj.mju_quat2Mat(mat,self.m.geom_quat[geom])
            local=self.m.geom_pos[geom]+h*np.array([[-1.],[1.]])*mat.reshape(3,3)[:,2]
            for i,v in enumerate(q):
                scratch.qpos[:len(v)]=v
                mj.mj_kinematics(self.m,scratch)
                out[i,j]=scratch.xpos[body]+local@scratch.xmat[body].reshape(3,3).T
            axis=np.array(tool['axis'],float)
            expected=np.asarray(tool['ends']).reshape(2,3)+q[:,j+1,None,None]*axis/np.linalg.norm(axis)
            if self.cfg['stop']=='hoist' and j==1:
                assert self.m.jnt_bodyid[3]==body
                expected[:,:,2]+=q[:,3,None]
            err=min(abs(out[:,j]-expected).max(),abs(out[:,j,::-1]-expected).max())
            assert err<1.e-5,(j,err)
            print('Verified bar',j+1,'peak slider travel',abs(q[:,j+1]).max(),'mm, endpoint error',err)
        return out

def read_archive(folder):
    spec=json.loads(next(folder.glob('config*.json')).read_text())
    tables=list(folder.glob('cycles*.csv'))
    if tables:
        with tables[0].open() as stream: rows=list(csv.DictReader(stream))
    else:
        cache=ROOT/'checks'/('partial_'+folder.name+'.jsonl')
        rows=[{k:str(v) for k,v in r.items()} for l in cache.open() if l.endswith('\n') for r in json.loads(l)]
    return spec,rows

def replay(c,rows,spec):
    warnings=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        seed=int(rows[0]['seed'])
        init=CheckedBottle(dict(c,step=spec.get('pack_step',.00025),mu=spec.get('pack_mu',.3))).pack(seed)
        sim=Replay(c,init,seed,True)
        observed=sim.run(len(rows))
        assert len(observed)==len(rows) and not warnings and not sim.full
        for row,ref in zip(observed,rows):
            row.update(warnings='',batch_limit_samples=sim.full)
            errors={k:(str(row.get(k)),v) for k,v in ref.items() if str(row.get(k))!=v}
            assert not errors,errors
        if sim.frames[-1][0]<sim.d.time-1e-8:sim.save()
        t,q,xyz,rot=map(np.array,zip(*sim.frames))
        bars=sim.solids(q)
        assert np.all(np.diff(t)>0) and np.allclose(np.linalg.det(rot),1)
        assert np.allclose(rot@rot.swapaxes(-1,-2),np.eye(3))
        assert all(np.isfinite(a).all() for a in (t,q,xyz,rot,bars))
        ids=np.where((xyz[:,:,2]<-32).any(axis=0))[0]
        assert set(ids)=={int(i) for row in observed for i in row['exits'].split()}
        assert len(ids)==sum(int(row['drops']) for row in observed)
        print(c['name'],len(ref),'archived fields match,',len(t),'samples,',len(ids),'exits')
        return dict(time=t,xyz=xyz,rot=rot,bars=bars,q=q,config=json.dumps(c),records=json.dumps(rows))
    finally:mj.set_mju_user_warning(old)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archive',type=Path)
    ap.add_argument('pill')
    ap.add_argument('seed',type=int)
    ap.add_argument('arms',nargs=2,metavar='DESIGN')
    ap.add_argument('--control',type=Path,help='Separate control archive, if applicable')
    ap.add_argument('--turns',type=int,default=1)
    args=ap.parse_args()
    runs=[]
    folders=[args.control or args.archive,args.archive]
    for name,folder in zip(args.arms,folders):
        spec,all_rows=read_archive(folder)
        c,=[v for v in spec['configs'] if (v['pill'],v['name'])==(args.pill,name)]
        rows=[r for r in all_rows if (r['pill'],r['design'],int(r['seed']))==(args.pill,name,args.seed)]
        rows=sorted(rows,key=lambda r:int(r['turn']))[:args.turns]
        assert rows and [int(r['turn']) for r in rows]==list(range(1,len(rows)+1))
        assert len(rows)==args.turns or rows[-1]['status']!='complete'
        runs.append(replay(c,rows,spec))
    a,b=runs
    for key in ('xyz','rot'):
        assert np.array_equal(a[key][0],b[key][0])
    na=min(len(a['time']),len(b['time']))
    eq=(a['xyz'][:na]==b['xyz'][:na]).all(axis=(1,2))&(a['rot'][:na]==b['rot'][:na]).all(axis=(1,2,3))
    common=int(np.logical_and.accumulate(eq).sum())
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=HERE/f'poses_{args.pill}_s{args.seed}_{stamp}';folder.mkdir()
    for run,name in zip(runs,['control','active']):
        np.savez_compressed(folder/f'{name}_{stamp}.npz',**run)
    manifest=dict(archives=[x.name for x in folders],arms=args.arms,seed=args.seed,pill=args.pill,
                  identical_initial_frames=common,rows=[json.loads(v['records']) for v in runs])
    (folder/f'match_{stamp}.json').write_text(json.dumps(manifest,indent=2))
    print(folder,flush=True)
if __name__=='__main__':main()

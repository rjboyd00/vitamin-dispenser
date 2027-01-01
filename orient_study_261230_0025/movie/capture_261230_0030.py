"""Recompute one archived first command in two arms and export true recorded poses."""
from pathlib import Path
import sys,json,csv
from datetime import datetime
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'source'))
from motion_261230_0027 import Oscillation,one,clean
from trial_261229_2305 import orientations
from loading_261230_0027 import CheckedBottle,mj

class Replay(Oscillation):
    def save(self):
        q=self.s.q
        yz=self.d.qpos[:2].copy() if self.s.sliding else np.zeros(2)
        self.frames.append((float(self.d.time),float(self.angle[0]),q[:,:3].copy(),
                            orientations(q),yz,self.d.qpos[:3].copy()))

ARMS=['track.cradle.fixed','track.cradle.YZ']

def select(folder):
    spec=json.loads(next(folder.glob('config*.json')).read_text())
    by={(c['pill'],c['name']):c for c in spec['configs'] if c['length']>=21}
    if list(folder.glob('cycles*.csv')):
        rs=list(csv.DictReader(next(folder.glob('cycles*.csv')).open()))
    else:
        cache=next((ROOT/'checks').glob('partial_'+folder.name+'.jsonl'))
        rs=[{k:str(v) for k,v in json.loads(line)[0].items()} for line in cache.open() if line.endswith('\n')]
    index={(r['pill'],int(r['seed']),r['design']):r for r in rs if r['turn']=='1'}
    options=[]
    for p in sorted({k[0] for k in by}):
        for seed in spec['seeds']:
            if not all((p,seed,k) in index for k in ARMS):continue
            l,r=[index[p,seed,k] for k in ARMS]
            assert l['pause_signature']==r['pause_signature'] and l['start_signature']==r['start_signature']
            if len(sys.argv)==3:
                if (p,str(seed))!=tuple(sys.argv[1:]):continue
            elif not int(l['at_top']) or clean(l)==clean(r): continue
            failure=l if clean(r) else r
            score=(failure['drops']=='0',clean(r),failure['status']=='stall',l['seated']!=r['seated'],
                   by[p,ARMS[0]]['shape']=='capsule',p,seed)
            print(score,l['status'],l['drops'],r['status'],r['drops'],flush=True)
            options.append((score,[(by[p,k],index[p,seed,k]) for k in ARMS]))
    assert options,'No opposite outcomes on first command'
    return max(options,key=lambda o:o[0])[1]

def reproduce(c,ref):
    warning=[]; old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warning.append)
    try:
        seed=int(ref['seed'])
        init=CheckedBottle(dict(c,step=.00025,mu=.3)).pack(seed)
        sim=Replay(c,init,seed,True)
        row,=sim.run(1)
        assert not warning and not sim.full
        row.update(warnings='',batch_limit_samples=0)
        errors={k:(str(row[k]),v) for k,v in ref.items() if str(row[k])!=v}
        assert not errors,errors
        if sim.frames[-1][0]<sim.d.time-1e-8:sim.save()
        t,angle,xyz,rot,yz,raw=map(np.array,zip(*sim.frames))
        assert np.all(np.diff(t)>0) and np.allclose(np.linalg.det(rot),1)
        assert np.allclose(rot@rot.swapaxes(-1,-2),np.eye(3))
        assert all(np.isfinite(a).all() for a in (t,xyz,rot,angle,yz,raw))
        ids=np.where((xyz[:,:,2]<-32).any(axis=0))[0]
        assert set(ids)==set(map(int,row['exits'].split()))
        assert len(ids)==int(row['drops'])==len(json.loads(row['chute_txyz']))
        return dict(time=t,angle=angle,xyz=xyz,rot=rot,offset=yz,q0to2=raw,config=json.dumps(c),row=json.dumps(ref))
    finally:mj.set_mju_user_warning(old)

def main():
    folder,=(ROOT/'results').glob('compare_*')
    cases=select(folder)
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    p=HERE/f'traces_{stamp}';p.mkdir()
    logs=[]
    for c,r in cases:
        print('selected',r['pill'],r['seed'],r['design'],r['status'],r['drops'],r['pinch_ms'],flush=True)
        logs.append(reproduce(c,r))
    for key in ['time','xyz','rot','angle']:
        pre=logs[0]['time']<=float(cases[0][1]['pause'])
        assert np.array_equal(logs[0][key][pre],logs[1][key][:sum(pre)])
    for obj,(c,r) in zip(logs,cases):
        np.savez_compressed(p/f"{c['motion'].lower()}_{stamp}.npz",**obj)
    (p/f"match_{stamp}.json").write_text(json.dumps(dict(archive=folder.name,arms=ARMS,
        matched_columns=len(cases[0][1]),frames_equal_through_pause=int(sum(pre)),rows=[r for c,r in cases]),indent=2))
    print(p,flush=True)
if __name__=='__main__':main()

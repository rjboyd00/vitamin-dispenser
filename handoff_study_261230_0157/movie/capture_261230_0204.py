"""Replay two selected first-turn results without changing their dynamics."""
from pathlib import Path
from datetime import datetime
import sys,csv,json
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'source'))
from follow_261230_0202 import Precision,winners,strict,collect,load,CheckedBottle,mj
from trial_261229_2305 import orientations

def compare():
    rows=load('follow')
    best=next(k for k in winners('follow') if k.startswith('G'))
    print(winners('follow'),flush=True)
    idx={(r['pill'],r['seed'],r['design']):r for r in rows if r['turn']==1}
    for d in ['low','high','flat']:
        for p,seed,name in sorted(idx):
            if name!=best: continue
            a=idx[p,seed,d]
            b=idx[p,seed,name]
            if bool(strict(a))!=bool(strict(b)) and a['drops']!=b['drops']:
                print(p,seed,d,best,*[[r[k] for k in ('status','drops','first_lip','first_angle','candidate','candidate_deg','seated','transfer_ms','pinch_ms')] for r in (a,b)])
    return best

class Capture(Precision):
    def radial(self):
        self.closure=(self.d.time,self.angle[0],self.s.q[:,:3].copy(),orientations(self.s.q))
        return super().radial()

def run(c,r,spec):
    messages=[]
    prior=mj.get_mju_user_warning()
    mj.set_mju_user_warning(messages.append)
    try:
        seed=int(r['seed'])
        init=CheckedBottle(dict(c,mu=spec['pack_mu'],step=spec['pack_step'])).pack(seed)
        trial=Capture(c,init,seed,True)
        row,=trial.run(1)
        assert not messages and not trial.full
        row.update(warnings='',batch_limit_samples=0)
        errors=[(k,str(row[k]),v) for k,v in r.items() if str(row[k])!=v]
        assert not errors,errors
        if trial.frames[-1][0]<trial.d.time-1.e-7:trial.save()
        t,angle,xyz,rot=map(np.asarray,zip(*trial.frames))
        assert np.all(np.diff(t)>0) and np.allclose(np.linalg.det(rot),1)
        assert np.allclose(rot@rot.swapaxes(-1,-2),np.eye(3))
        ids=np.nonzero((xyz[:,:,2]<-32).any(axis=0))[0]
        assert set(map(int,row['exits'].split()))==set(ids) and len(ids)==int(r['drops'])
        evt,ang,centers,mats=trial.closure
        print(c['pill'],c['name'],seed,len(r),'columns matched with',len(t),'samples,',len(ids),'out')
        return dict(config=json.dumps(c),row=json.dumps(r),time=t,angle=angle,xyz=xyz,rot=rot,
                    close_t=evt,close_ang=ang,close_xyz=centers,close_rot=mats)
    finally:mj.set_mju_user_warning(prior)

def main():
    if len(sys.argv)==1:
        compare()
        return
    p,seed,control,design=sys.argv[1:]
    folder,=(ROOT/'results').glob('follow_*')
    spec=json.loads(next(folder.glob('config*.json')).read_text())
    with next(folder.glob('cycles*csv')).open() as h:rows=list(csv.DictReader(h))
    logs=[]
    for k in [control,design]:
        c,=[x for x in spec['configs'] if x['name']==k and x['pill']==p]
        r,=[x for x in rows if (x['pill'],x['seed'],x['design'],x['turn'])==(p,seed,k,'1')]
        logs.append(run(c,r,spec))
    assert all(np.array_equal(logs[0][key][0],logs[1][key][0]) for key in ('xyz','rot'))
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    dest=HERE/f"poses_{p}_s{seed}_{stamp}";dest.mkdir()
    for key,log in zip(['control','candidate'],logs):
        np.savez_compressed(dest/f'{key}_{stamp}.npz',**log)
    print(dest)
if __name__=='__main__':main()

"""Save actual first-closure poses. Read-only replay, not new starts."""
from pipe_261230_0140 import *
from rail_261230_0142 import *
from tally_261230_0135 import ROOT
from datetime import datetime
import json
class Capture:
    def radial(self):
        r=super().radial()
        self.pose=dict(q=self.s.q.tolist(),angle=float(self.d.qpos[0]),candidate=int(r['candidate']),seat=int(r['seated']))
        return r
class RC(Capture,RailTrial):pass
class PC(Capture,PipeTrial):pass

def get(k):
    p,seed='size00',7101
    is_tube=k in ['half','lip','shallow']
    c=pipe(p,k) if is_tube else rail(p,k)
    ref=next(r for r in load('tube' if is_tube else 'rail') if r['design']==c['name'] and r['pill']==p and r['seed']==seed and r['turn']==1)
    poses=CheckedBottle(c).pack(seed)
    q=(PC if is_tube else RC)(c,poses,seed)
    row=q.run(1)[0]
    fields=['start_signature','pause_signature','candidate','drops','status','seated','lowest_z','end','pinch_ms']
    assert all(row[x]==ref[x] for x in fields)
    return dict(cfg=c,seed=seed,pose=q.pose,checked={x:row[x] for x in fields})

if __name__=='__main__':
    data={k:get(k) for k in ['roof','flat','half','lip','shallow']}
    path=ROOT/'diagrams'/datetime.now().strftime('snapshots_%y%m%d_%H%M.json')
    with path.open('x') as f:json.dump(data,f)
    print(path)

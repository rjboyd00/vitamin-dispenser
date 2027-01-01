"""Verify the independent benchmark export by replaying its poses through the reference model."""
import csv, hashlib, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT.parent / 'handoff_study_261230_0157'
sys.dont_write_bytecode=True
sys.path.insert(0,str(PRIOR/'source'))
from sensitivity_261230_0207 import Transfer, Sensitivity
from tally_261230_0135 import numeric

def replay(args):
    c,pk,batch,records=args
    q=np.array(pk['q_before_offset'],dtype='<f8')
    assert hashlib.sha256(q.tobytes()).hexdigest()==pk['signature']
    trial=Transfer if batch=='verify' else Sensitivity
    t=trial(c,q,pk['seed'])
    assert np.array_equal(t.s.q,pk['q']) and not t.d.qvel.any()
    actual=t.run(2)
    assert t.full==0 and len(actual)==len(records)
    for row,record in zip(actual,records):
        row.update(warnings='',batch_limit_samples=t.full)
        assert str(record['design'])==row['design']
        assert set(row)==set(record)
        diff=[k for k in row if str(row[k])!=record[k]]
        assert not diff,[(k,row[k],record[k]) for k in diff]
    return dict(pill=c['pill'],seed=pk['seed'],design=c['name'],step_us=c['step']*1e6,
                turns=len(actual),compared_fields=len(actual[0]),hash=pk['signature'])

if __name__=='__main__':
    path=Path(sys.argv[1])
    data=json.loads(path.read_text())
    jobs=[]
    for stage,configs in data['stage_configs'].items():
        prior,=(PRIOR/'results').glob(f'{stage}_*/cycles_*.csv')
        block=defaultdict(list)
        with prior.open() as f:
            for r in csv.DictReader(f):
                if int(r['turn'])<=2:
                    block[r['design'],r['pill'],int(r['seed'])].append(r)
        for key,profile in configs.items():
            for pk in data['packs']:
                c=profile[pk['pill']]
                expected=block[c['name'],pk['pill'],pk['seed']]
                ref=sorted([r for r in data['baselines'] if r['pill']==pk['pill'] and r['seed']==pk['seed']
                            and r['design']==key and r['source']==stage],key=lambda r:r['turn'])
                assert len(expected)==len(ref)>0
                for one,other in zip(expected,ref):
                    assert all(other[k]==numeric(v) for k,v in one.items() if k!='design')
                jobs.append((c,pk,stage,expected))
    assert len(jobs)==144
    with ProcessPoolExecutor(max_workers=6) as ex:
        results=[]
        for i,row in enumerate(ex.map(replay,jobs),start=1):
            results.append(row)
            if i%24==0:print(i,'starts matched',flush=True)
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    target=ROOT/'input'/f'reference_check_{stamp}.csv'
    assert sum(r['turns'] for r in results)==len(data['baselines'])
    with target.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)
    print(target,len(data['baselines']),'rows matched')

"""Reconstruct every uninterrupted prefix directly from the saved five-request cycles."""
from collections import defaultdict
import csv,json
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BATCH='replicate_261230_0156'
LABELS={'roof.tall':'fixed','roof.tall.moving.0.0':'yielding','roof.tall.moving.2.5':'lifted'}


def outcome(r):
    if r['status']!='complete':return r['status']
    if int(r['drops'])==0:return 'empty'
    if int(r['drops'])>1:return 'multiple'
    return 'pinch' if float(r['pinch_ms'])>=10 else 'clean'


def review():
    folder=ROOT/'results'/BATCH
    with next(folder.glob('cycles*.csv')).open() as f:rows=list(csv.DictReader(f))
    checkpoint=ROOT/'checks'/f'partial_{BATCH}.jsonl'
    if checkpoint.exists():
        saved=[r for line in checkpoint.read_text().splitlines() for r in json.loads(line)]
        for a,b in zip(rows,saved,strict=True):
            for k in ('design','pill','seed','turn','start_signature','pause_signature','status','drops','pinch_ms','end'):
                assert a[k]==str(b[k]),(k,a[k],b[k])
    grouped=defaultdict(list)
    for r in rows:grouped[r['design'],r['pill'],r['seed']].append(r)
    assert len(grouped)==3*24 and len(rows)==328
    totals={k:[0]*5 for k in LABELS}
    output=[]
    for (k,p,s),rs in sorted(grouped.items()):
        rs.sort(key=lambda r:int(r['turn']))
        assert [int(r['turn']) for r in rs]==list(range(1,len(rs)+1))
        assert len(rs)==5 or rs[-1]['status']!='complete'
        result=[outcome(r) for r in rs]+['unattempted']*(5-len(rs))
        prefix=next((i for i,state in enumerate(result) if state!='clean'),5)
        for i in range(prefix):totals[k][i]+=1
        out=dict(cover=LABELS[k],design=k,pill=p,seed=s,consecutive_clean=prefix)
        for i,state in enumerate(result):
            out[f'turn_{i+1}']=state
            out[f'pinch_ms_{i+1}']=rs[i]['pinch_ms'] if i<len(rs) else ''
        output.append(out)
    assert [v[-1] for v in totals.values()]==[1,3,7],totals
    print('Uninterrupted clean deliveries from turn 1 through turns 1, 2, 3, 4, and 5')
    for k,v in totals.items():print(LABELS[k],v)
    path=ROOT/'analysis'/datetime.now().strftime('sequences_%y%m%d_%H%M.csv')
    with path.open('x') as f:
        writer=csv.DictWriter(f,fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)
    print(path)

if __name__=='__main__':review()

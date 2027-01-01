"""Read completed runs only. Count at most two consecutive attempts per requested start."""
from pathlib import Path
from collections import defaultdict, Counter
from statistics import median
import csv, json
HERE = Path(__file__).resolve().parent
NAMES={'track':'Track', 'V':'V taper', 'U':'Deep U'}

def clean(row):
    return row['status']=='complete' and row['drops']=='1' and int(row['pinch_ms'])<10

def read():
    data=defaultdict(dict)
    for path in sorted(HERE.glob('groove_cycles_*.csv')):
        cfg=json.loads(path.with_name(path.name.replace('cycles','config')).with_suffix('.json').read_text())
        seen=set()
        with path.open() as f:
            for row in csv.DictReader(f):
                key=row['pill'],int(row['seed']),int(row['turn'])
                d=row['groove']
                assert key not in data[d]
                assert not row['warnings'] and row['batch_limit_samples']=='0'
                data[d][key]=row
                if key[-1]==1:seen.add((d,*key[:2]))
        assert len(seen)==len(cfg['configs'])*len(cfg['seeds'])
        for d,p,s in seen:
            assert ((p,s,2) in data[d])==(data[d][p,s,1]['status']=='complete')
    starts={k for k in data['track'] if k[-1]==1}
    for d in NAMES:
        assert starts=={k for k in data[d] if k[-1]==1}
    for key in starts:
        assert len({data[d][key]['start_signature'] for d in NAMES})==1
    return data

def summarize(group):
    first={k:r for k,r in group.items() if k[-1]==1}
    events=list(group.values())
    dwell=[r for r in events if r['at_top']=='1']
    rows=dict(starts=len(first),clean1=sum(map(clean,first.values())),
              both=sum(clean(r) and (p,s,2) in group and clean(group[p,s,2]) for (p,s,_),r in first.items()),
              turns=len(events),clean=sum(map(clean,events)),
              empty=sum(r['status']=='complete' and r['drops']=='0' for r in events),
              stops=sum(r['status']!='complete' for r in events),
              pinch=sum(int(r['pinch_ms'])>=10 for r in events),
              multi=sum(int(r['drops'])>1 for r in events))
    for pop,suffix in [(dwell,''),([r for r in dwell if r['turn']=='1'],'_first')]:
        rows['sampled'+suffix]=len(pop)
        rows['seated'+suffix]=sum(int(r['seated']) for r in pop)
        rows['high'+suffix]=sum(int(r['wait_above']) for r in pop)
        for rank in range(1,5):
            angles=[float(r[f'angle{rank}']) for r in pop]
            rows[f'axis{rank}'+suffix]=sum(a<=15 for a in angles)
            rows[f'median{rank}'+suffix]=round(median(angles),2)
            rows[f'queue{rank}'+suffix]=sum(int(r['queue'])>=rank for r in pop)
    return rows

if __name__=='__main__':
    data=read()
    for d in NAMES:
        group=data[d]
        print(d,summarize(group))
        print(Counter((r['status'],r['drops'],r['queue']) for r in group.values()))
        print('paired clean turns 1',Counter((clean(data['track'][k]),clean(r)) for k,r in group.items() if k[-1]==1))

"""Counts per requested start and per attempted turn. No imputation after a stop."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,sys,statistics
ROOT=Path(__file__).resolve().parents[1]

def numeric(x):
    try:return int(x)
    except ValueError:
        try:return float(x)
        except ValueError:return x

def load(tag):
    path,=(ROOT/'results').glob(tag+'_2*')
    files=list(path.glob('cycles*.csv'))
    if not files:
        tmp,=(ROOT/'checks').glob('partial_'+tag+'_2*.jsonl')
        return [r for seq in map(json.loads,tmp.read_text().splitlines()) for r in seq]
    return [{k:numeric(v) for k,v in x.items()} for x in csv.DictReader(files[0].open())]

def collect(rows,keys):
    d=defaultdict(list)
    for r in rows:d[tuple(r[k] for k in keys.split())].append(r)
    return d

def clean(r):
    return r['status']=='complete' and r['drops']==1 and r['pinch_ms']<10

def count(rs):
    seq=collect(rs,'pill seed')
    s=[r for r in rs if r['seated']]
    return dict(starts=len(seq),one=sum(clean(v[0]) for v in seq.values()),
        two=sum(len(v)>=2 and all(map(clean,v[:2])) for v in seq.values()),
        three=sum(len(v)>=3 and all(map(clean,v[:3])) for v in seq.values()),
        turns=len(rs),ok=sum(map(clean,rs)),
        high=sum(r['wait_above'] for r in rs),empty=sum(r['status']=='complete' and r['drops']==0 for r in rs),
        stops=sum(r['status']!='complete' for r in rs),pinch=sum(r['pinch_ms']>=10 for r in rs),
        multi=sum(r['drops']>1 for r in rs),seats=len(s),rim=sum(r['follower_wheel_ms']>0 for r in s),
        resist=sum(r['follower_Nmm']>=1 for r in s),held=sum(r['held_ms']>=.9*r['sector_ms'] for r in s),
        hits=sum(r['brake_on_seat'] for r in s),pinwheel=sum(r['brake_wheel_ms']>0 for r in s),
        misid=sum(str(r['candidate'])!=str(r['exits']) and r['drops']>0 for r in s))

if __name__=='__main__':
    for tag in sys.argv[1:]:
        rows=load(tag)
        print(tag,Counter(r['status'] for r in rows))
        print(f'{"Design":18}',*count(rows))
        for (name,),rs in sorted(collect(rows,'design').items()):
            print(f'{name:18}',*count(rs).values())

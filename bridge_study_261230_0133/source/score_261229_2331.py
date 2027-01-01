"""Metrics on independent pile starts."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parents[1]
def get(tag):
    folder,=(ROOT/'results').glob(tag+'_*')
    return list(csv.DictReader(next(folder.glob('cycles*csv')).open()))
def clean(r):
    return r['status']=='complete' and r['drops']=='1' and int(r['pinch_ms'])<10
def score(g):
    return (len(g),sum(map(clean,g)),sum(r['status']=='stall' for r in g),sum(r['status']=='timeout' for r in g),sum(r['drops']=='0' and r['status']=='complete' for r in g),sum(int(r['drops'])>1 for r in g),sum(int(r['pinch_ms'])>=10 for r in g))
def group(rows,key):
    d=defaultdict(list)
    for r in rows:d[key(r)].append(r)
    return d
if __name__=='__main__':
    import sys
    rows=get(sys.argv[1])
    options=sorted(set(r['design'].split('.',1)[1] for r in rows))
    print('first',len(rows),options)
    for k in options:print(k,score([r for r in rows if r['design'].split('.',1)[1]==k]))
    for p,g in sorted(group(rows,lambda r:r['pill']).items()):
        print(p,*[sum(clean(r) for r in g if r['design'].split('.',1)[1]==k) for k in options])

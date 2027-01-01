"""Fill in remaining 62.5 µs matched replay groups."""
from replay_270101_1227 import *
if __name__=='__main__':
    keep=set()
    for line in (D/'starts_270101_1227.jsonl').read_text().splitlines():
        r=json.loads(line)['row'];keep.add((r['seed'],r['us']))
    rows=[x for x in csv.DictReader(gzip.open(T/'check_625_270101_1217.csv.gz','rt')) if x['arm']=='shelf'and (x['seed'],x['us']) not in keep]
    assert len(rows)==74
    with ThreadPoolExecutor(2)as pool,(D/'extra_270101_1228.jsonl').open('w')as f:
        for r in pool.map(run,rows):f.write(json.dumps(r,separators=(',',':'))+'\n');f.flush()

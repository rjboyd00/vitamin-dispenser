"""Recover the first two interrupted tables and complete them without overwriting any source.
Use --fresh in a clean copy containing the earlier project but no partial files.
"""
import hashlib, io, json, zlib, sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'clearance_270101_1532'))
from banks_270101_1538 import *
D=Path(__file__).resolve().parent
stamp='270101_1541'

def resume(mode,inputs,settings,fn):
    np.random.default_rng(34338).shuffle(inputs)
    old=K/f'{mode}_270101_1538.csv.gz'
    data=old.read_bytes() if '--fresh' not in sys.argv else b''
    rows=[]
    if data:
        reader=zlib.decompressobj(31)
        text=reader.decompress(data).decode()
        assert text.endswith('\n')
        rows=list(csv.DictReader(io.StringIO(text)))
        assert all(None not in r and None not in r.values()for r in rows)
    assert len(rows)%len(settings)==0
    keep=len(rows)//len(settings)
    def order(seq):
        return [(job[:3],p.name)for job in seq for p in settings]
    assert [(key(row),row['arm'])for row in rows]==order(inputs[:keep])
    print(mode,len(rows),'retained',len(inputs)-keep,'jobs left',flush=True)
    output=D/(mode+'_'+stamp+'.csv.gz')
    with gzip.open(output,'xt')as f,ThreadPoolExecutor(4)as pool:
        writer=None
        def append(r):
            nonlocal writer
            if writer is None:
                writer=csv.DictWriter(f,list(r))
                writer.writeheader()
            assert set(r)==set(writer.fieldnames)
            writer.writerow(r)
        for r in rows:append(r)
        for n,group in enumerate(pool.map(fn,inputs[keep:]),keep+1):
            for r in group:append(r)
            if n%10==0 or n==len(inputs):
                f.flush()
                print(mode,n,len(inputs),flush=True)
    with gzip.open(output,'rt')as f:complete=list(csv.DictReader(f))
    assert [(key(row),row['arm'])for row in complete]==order(inputs)
    assert rows==complete[:len(rows)]
    return dict(stem=mode,source_bytes=len(data),source_sha256=hashlib.sha256(data).hexdigest(),
                retained=len(rows),calculated=len(complete)-len(rows),rows=len(complete))
if __name__=='__main__':
    results=[resume('all',plans(group17,range(3)),[shallow],follow),
             resume('extra',plans(learn_ids,[0]),banks,lambda job:compare(job,banks,438000000,impl=Motion))]
    with (D/f'continuity_{stamp}.json').open('x')as f:json.dump(results,f,indent=2)
    print(results)

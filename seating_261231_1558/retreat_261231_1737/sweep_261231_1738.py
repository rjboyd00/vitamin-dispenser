"""Paired randomized starts on a seated queue. A geometry screen, not a bottle test."""
from cassette_261231_1737 import *
import multiprocessing as mp,json,random
from datetime import datetime
from collections import Counter
STROKES=(-1,0,1,2,3,4.5,6)
def simulate(args):
    case,rounds,base,strokes,rig,ctrl=args
    cassette=Cassette(case,**rig)
    output=[]
    for rep in range(rounds):
        seed=base+case*10000+rep
        for move in strokes:
            res,_=cassette.run(seed,move,**ctrl)
            output.append([case,cassette.id,rep,seed,move,res['code'],*[f'{res[k]:.7g}'for k in FIELDS]])
    return output

def screen(dest,ids,rounds,base,strokes,rig=None,ctrl=None,workers=10):
    cases=list(ids)
    random.Random(472).shuffle(cases)
    assert len(set(cases))==len(cases)
    assert rounds<10000
    plan=dict(cases=len(cases),rounds=rounds,base=base,motions=strokes,rig=rig or {},control=ctrl or {},solver=mj.__version__,numpy=np.__version__)
    dest.with_suffix('.json').write_text(json.dumps(plan,indent=2))
    start=time.time()
    count=0
    success=Counter()
    with dest.open('xb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=2)as gz,mp.get_context('spawn').Pool(workers)as pool:
        def emit(r):gz.write((','.join(map(str,r))+'\n').encode())
        emit(['case','row','round','seed','stroke','code',*FIELDS])
        jobs=[(i,rounds,base,strokes,rig or {},ctrl or {})for i in cases]
        for j,rows in enumerate(pool.imap_unordered(simulate,jobs,chunksize=3),1):
            for r in rows:
                assert float(r[7])<1e-5 and r[5]!=-4
                emit(r)
                count+=1
                success[r[4]]+=int(float(r[-1]))
            if j%300==0 or j==len(cases):
                gz.flush()
                print(datetime.now(),j,count,'trials',round(time.time()-start,1),'s',dict(success),flush=True)
    assert count==len(cases)*rounds*len(strokes)
if __name__=='__main__':
    screen(HERE/datetime.now().strftime('queue_%y%m%d_%H%M.csv.gz'),range(len(lib.cases)),3,340200000,STROKES,workers=10)

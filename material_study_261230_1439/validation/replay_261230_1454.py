"""Compile from scratch and compare a small cross-section with archived trajectories."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from model_261230_1440 import build,run
from analysis_261230_1449 import matrix,load,BASE,select
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
def verify(item):
    task,old=item
    new=run(task)
    assert len(new)==len(old)
    for x,y in zip(new,old):
        diff=[k for k in x if str(x[k])!=y[k]]
        assert not diff,(x['case'],x['seed'],diff)
    return len(old)
if __name__=='__main__':
    build()
    jobs=[]
    for key,(packs,arms,steps,cycles) in matrix().items():
        data=load(key)
        for i,us in enumerate(steps):
            pack=packs[5 if i==0 else 2]
            label=list(arms)[-1]
            s=replace(arms[label],cycles=cycles,us=us)
            old=[r for r in data if r['case']==label and r['signature']==pack['signature'] and float(r['us'])==us]
            assert old
            jobs.append(((BASE,pack,label,s),old))
    with ThreadPoolExecutor(5) as pool:print(len(jobs),'replays,',sum(pool.map(verify,jobs)),'matched turn records')

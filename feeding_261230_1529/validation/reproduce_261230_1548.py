"""Recompile and compare stored per-command metrics for each tested mechanism family."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from analyze_261230_1544 import *
from solo_261230_1536 import compile_solo,single
from refine_261230_1540 import alternate
import feed_261230_1530 as solver
def trial(t):
    tag,name,p,l,u,n=t
    rows=run((name,p,l,u,n))
    expected=[r for r in records(tag) if r['design']==name and r['signature']==p['signature'] and float(r['us'])==u and r['case']==l]
    assert len(rows)==len(expected)>0
    for x,y in zip(rows,expected):
        bad=[k for k in x if str(x[k])!=y[k]]
        assert not bad,(tag,name,bad)
    return len(rows)
def main():
    build();compile_solo()
    jobs=[]
    for k,(names,packs,laws,steps,n) in panel().items():
        if k=='unique':continue
        for u in steps:
            for l in laws:
                jobs.append((k,names[1 if len(names)>1 else 0],packs[5],l,u,n))
    with ThreadPoolExecutor(6) as pool:
        count=sum(pool.map(trial,jobs))
    solver.BIN=alternate()
    count+=trial(('unique','locked',SUB[3],'low23',12.5,5))
    print(len(jobs)+1,'starts exactly matched',count,'commands')
    for t,k in [('vtrial','vfast8'),('vextra','vfastwall3'),('solo','free55'),('trough','raise28'),('repeat','raise44')]:
        y=next(r for r in records(t) if r['design']==k)
        x=single((k,y['pill'],float(y['angle']),float(y['x']),float(y['us'])))
        for c,v in x.items():
            assert str(v)==y[c] or float(v)==float(y[c]),(c,v,y[c])
    print('Five matched isolated tests')
if __name__=='__main__':main()

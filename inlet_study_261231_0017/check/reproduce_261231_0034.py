"""Compile both drivers from the distributed sources and replay a sample of full command histories."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from analyze_261231_0030 import *
from mount_261231_0021 import use_mount
def check(saved,task):
    name,p,law,u,n=task
    rows=run(task)
    expected=[t for t in saved if t['design']==name and t['signature']==p['signature'] and t['case']==law and float(t['us'])==u]
    assert len(expected)==len(rows)>0
    for r,t in zip(rows,expected):
        bad=[k for k,v in r.items() if str(v)!=t[k]]
        assert not bad,(name,p['seed'],p['pill'],bad)
    return len(rows)
def main():
    build()
    sample=[]
    for k,tasks_ in matrix().items():
        if k=='angle':continue
        rs=records(k)
        for law in sorted({t[2] for t in tasks_}):
            choices=[t for t in tasks_ if t[2]==law]
            sample.append((rs,choices[len(choices)//3]))
    with next((ROOT/'data').glob('quiet*.csv')).open() as f:sample.append((list(csv.DictReader(f)),(BASELINE,TEST[5],OFF,12.5,5)))
    with ThreadPoolExecutor(7) as pool:
        n=sum(pool.map(lambda t:check(*t),sample))
    use_mount(True)
    n+=check(records('angle'),matrix()['angle'][8])
    print(len(sample)+1,'exact matched starts and',n,'matched commands')
if __name__=='__main__':main()

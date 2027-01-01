"""Regenerate the selected first command and compare each field to the archived run."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'stairs_261231_0101/source'))
from port_261231_0112 import *
from partial_261231_0112 import low
from concurrent.futures import ThreadPoolExecutor
import tempfile
pack=next(p for p in NEW if p['seed']==155401 and p['pill']=='BI1')
def export(case):
    arm,p,tag=case
    with tempfile.TemporaryDirectory(dir=here) as work:
        f=Path(work)/'trace_261231_1227.csv'
        r=run((arm,p,OFF,12.5,1),trace=f)[0]
        old=next(x for x in records(tag) if x['design']==arm and x['signature']==p['signature'] and x['turn']=='1')
        diff=[k for k in old if k!='cycles' and str(r[k])!=old[k]]
        print(arm,r['seat'],r['closure_s'],'differences',diff)
        assert not diff
        a=np.loadtxt(f,delimiter=',')
        row=a[np.where(a[:,0]<r['closure_s'])[0][-1]]
        assert row[0]==1.33
        return {'arm':arm,'poses':row[2:-8].reshape((-1,6)).tolist(),'offset':row[-8:-6].tolist(),'diameter':p['diameter'],'length':p['length'],'seat':r['seat'],'time':row[0]}
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        runs=list(pool.map(export,[(WIDE,pack,'outlet'),(CAND,low(pack),'reduced')]))
    (here/'poses_261231_1227.json').write_text(json.dumps(runs))

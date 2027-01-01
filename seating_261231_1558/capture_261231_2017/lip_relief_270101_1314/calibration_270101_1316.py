"""Test two separately identified calibrated jaw stalls with matching references."""
import sys
from pathlib import Path
D1=Path(__file__).resolve().parent
sys.path.insert(0,str(D1.parent/'landing_270101_1307'))
from slope_270101_1313 import *
from edge_270101_1316 import edge
def one(ob):
    i,l,us,d=ob
    tr=make_trial((i,l,1,us,1),ref,models={i:edge(assignment[i],d)})
    q=tr.trial()
    assert q['seed']=={663:122063697,6067:122582433}[i]
    return dict(**q,relief_mm=d)
if __name__=='__main__':
    rows=[(i,l,u,d)for i,l in [(663,'pile'),(6067,'solo')] for u in (62.5,31.25)for d in (0,.4,.2)]
    with ThreadPoolExecutor(3)as p,open(D1/'calibration_270101_1316.csv','x')as f:
        w=None
        for r in p.map(one,rows):
            if not w:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush()
            print(r['case'],r['us'],r['relief_mm'],r['outcome'],r['opposing_ms'],r['lower'],flush=True)

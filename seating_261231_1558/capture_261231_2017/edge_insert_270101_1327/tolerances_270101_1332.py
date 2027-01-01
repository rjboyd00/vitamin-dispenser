"""Add ±0.25 mm span stress and narrower 4.90 mm shelf checks."""
from geometry_270101_1328 import *
if __name__=='__main__':
    out=[]
    for w in (5.6,4.9):
        for t in (.10,.25):
            cases=[i for i in ids if w!=4.9 or lib.rows[i]['shape']!='capsule' and raw[i,2]<=4.300001]
            rows=[fit(i,w,15.15,t)for i in cases]
            print(w,t,len(rows),'unresolved pairs',[q['case']for q in rows if q['pair']=='unresolved'],'edge fit loss',[q['case']for q in rows if not q['edge_ok']])
            out+=rows
    with open(D/'tolerances_270101_1332.csv','x')as f:
        a=csv.DictWriter(f,fieldnames=list(out[0]));a.writeheader();a.writerows(out)

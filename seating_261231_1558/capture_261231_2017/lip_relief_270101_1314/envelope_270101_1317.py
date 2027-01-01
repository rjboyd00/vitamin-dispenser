"""Recheck full containment of two identical tablets in the Long rotor at altered floor heights."""
from pathlib import Path
import sys,csv,gzip
D1=Path(__file__).resolve().parent
K=D1.parent/'clutch_270101_1243'
sys.path.insert(0,str(D1.parents[1]/'inserts_261231_1653'))
from polish_261231_1659 import hullcheck,check,e,raw,np
rows=[v for name in ('shared_270101_1256','holdout_270101_1300') for v in csv.DictReader(gzip.open(K/(name+'.csv.gz'),'rt')) if v['hardware']=='Long']
ids=sorted(set(int(q['case'])for q in rows))
assert len(ids)==24
ledger={int(q['row']):q for q in csv.DictReader(gzip.open(K/'sharing_270101_1255.csv.gz','rt'))}
floor=16.363460535539506
rec=[]
for i in ids:
    for lower in (0,.25,.50):
        for tol in (.1,.25):
            dims=np.array([16.2,9.6,22-floor+lower])+tol
            passed=check(e[i:i+1],dims,18000,26)[0]>0
            ans='ellipsoid' if passed else 'hull' if hullcheck(i,[dims],18000,27)[0]>0 else 'unresolved'
            prior=ledger[i]['9013_'+str(round(tol*100))]
            if not lower and prior!="no_flat":assert (ans!='unresolved')==(prior in ('ellipsoid','hull')),(i,ans,prior)
            rec.append(dict(case=i,shape=ledger[i]['shape'],floor_drop_mm=lower,added_span_mm=tol,
                    pair_exclusion=ans,prior=prior))
with open(D1/'envelope_270101_1317.csv','x')as f:
    w=csv.DictWriter(f,fieldnames=list(rec[0]));w.writeheader();w.writerows(rec)
for t in (.1,.25):
    for a in (0,.25,.50):
        g=[r['case']for r in rec if r['added_span_mm']==t and r['floor_drop_mm']==a and r['pair_exclusion']=='unresolved']
        print(t,a,g)

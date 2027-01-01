"""Retest all 1,022 earlier straight-pocket candidates at both fit signs and under cover."""
from audit_270101_1508 import D, F, L, W, C, read, table, lib, certificate, core, r, STAMP
from collections import Counter
import numpy as np
from scipy.spatial import ConvexHull
PROFILES=[F,16.70,17.,17.30,17.50,17.70,17.90,18.10]
BUDGETS=[('span10',.1,0.),('span10_ecc295',.1,.295)]
def check(i):
    src=lib.vertices(i).astype(float)[:,[2,0,1]]
    src-=(src.max(0)+src.min(0))/2
    y,x,t=src.T
    k,_=core(i,r)
    equations=ConvexHull(src).equations
    assert np.max(k@equations[:,:3].T+equations[:,3]+r)<-1e-8
    assert max(np.ptp(y)+.60-L,np.ptp(x)+.60-W)<1e-6
    near=min(np.min(np.sqrt(21.45**2-x*x)-(z-z.min())) for z in [t,-t])
    out=[]
    for budget,tol,run in BUDGETS:
        limit=min(np.min(np.sqrt((21.75-tol-run)**2-x*x)-(z-z.min())) for z in [t,-t])
        candidates=[a for a in PROFILES if a<=limit]
        answers=dict(zip(candidates,certificate(i,candidates,r,tol,run) if candidates else []))
        for f in PROFILES:
            status='no_flat_margin' if f not in answers else 'both' if answers[f]>0 else 'unresolved'
            out.append(dict(case=i,shape=lib.rows[i]['shape'],group17=near>=17.7,budget=budget,
                            floor=f,limit=limit,nodes=answers.get(f,''),status=status))
    return out
def main():
    fam=[int(z['row'])for z in read(C/'sharing_270101_1255.csv.gz') if z['7962_10'] in ('ellipsoid','hull')]
    assert len(fam)==1022
    records=[]
    print(STAMP,flush=True)
    for j,i in enumerate(fam):
        records.extend(check(i))
        if j%200==199:print(j+1,flush=True)
    table('narrow',records)
    agg=[]
    for budget,_,_ in BUDGETS:
        for cohort in ('all','group17'):
            rows=[z for z in records if z['budget']==budget and (cohort=='all' or z['group17'])]
            stock={z['case'] for z in rows if z['floor']==F and z['status']=='both'}
            any_level={z['case'] for z in rows if z['status']=='both'}
            for f in PROFILES:
                subset=[z for z in rows if z['floor']==f]
                passed={z['case'] for z in subset if z['status']=='both'}
                unresolved=sum(z['status']=='unresolved' for z in subset)
                agg.append(dict(budget=budget,cohort=cohort,floor=f,models=len(subset),
                    flat=len(passed)+unresolved,both=len(passed),unknown=unresolved,
                    stock_or_this=len(passed|stock),any_of_eight=len(any_level)))
    table('portfolio',agg)
if __name__=='__main__':main()

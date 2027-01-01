"""Reproduce early multiple exits, with paired pocket and time-step changes. Diagnostic only."""
from campaign_261231_1625 import *
from contextlib import closing
import csv,concurrent.futures
def run_one(task):
    c,load,rr,arm,us=task
    s=setup(c,arm,load,rr,us/1e6)
    rng=seed(c,load,rr)
    code,tr,stats=s.motion(rng,load)
    row=score(s,code,tr,stats)
    if us==250:
        with closing(read())as db:
            frozen=single(db,c,NAMES.index(arm),load,rr)
            assert frozen is not None and frozen.tobytes()==row.tobytes()
    i=160
    q=tr[:,-s.n*7:].reshape(len(tr),s.n,7)
    ids=stats[7+s.n:7+2*s.n]
    det=[]
    for j,t in enumerate(ids):
        if t<=0:continue
        assert np.any(q[:,j,2]<-32)
        det.append((round(float(t),6),j+1))
    h=tr[:,s.model.joint('drum').qposadr[0]]
    result=decode(row)
    return dict(case_id=c,arm=arm,load=load,round=rr+1,seed=rng,dt_us=us,
        crossings_s_body=json.dumps(sorted(det)),drum_at_close_deg=round(math.degrees(h[i]),3) if i<len(h)else None,
        drum_at_end_deg=round(math.degrees(h[-1]),3),centers_at_close=json.dumps(q[i,:,:3].round(2).tolist()) if i<len(h) else '',
        **result)

if __name__=='__main__':
    # Chosen deliberately after examining the first complete blocks. Never pool with the campaign.
    with closing(read())as db:
        cases=[(c,l,r) for c in (2074,12505) for l in ('last2','pile')for r in range(BLOCK)
               if decode(single(db,c,NAMES.index('line-wing'),l,r))['double']]
    jobs=[(*task,d,h)for task in cases for d in ['line-wing','line-matched'] for h in [250,125,62.5]]
    path=HERE/('double_check_'+datetime.now().strftime('%y%m%d_%H%M')+'.csv')
    print(path,len(jobs))
    with concurrent.futures.ProcessPoolExecutor(5)as pool,path.open('x') as f:
        for i,row in enumerate(pool.map(run_one,jobs)):
            if not i:w=csv.DictWriter(f,row.keys());w.writeheader()
            w.writerow(row)
            print(row['case_id'],row['load'],row['round'],row['arm'],row['dt_us'],row['outcome'],row['exits'],row['max_overlap_mm'],flush=True)

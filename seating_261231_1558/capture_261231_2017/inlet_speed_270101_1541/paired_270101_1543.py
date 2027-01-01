"""Summaries of approach, transit time and contact under identical poses and drives."""
from pathlib import Path
import csv,gzip
from collections import defaultdict
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
FN='270101_1543'
def read(stem):
    p,=HERE.glob(stem+'_*.csv.gz')
    with gzip.open(p,'rt') as f:
        records=list(csv.DictReader(f))
    assert len(records)==135*(4 if stem in ('ramp','check') else 8)
    return records
def write(name,records):
    path=HERE/f'{name}_{FN}.csv'
    with path.open('x',newline='') as f:
        c=csv.DictWriter(f,list(records[0]));c.writeheader();c.writerows(records)
def speed(r):
    return format(float(r['start_hz']),'g')+'_to_18' if 'start_hz' in r else format(float(r['hz']),'g')
def key(r):
    return (int(r['case']),r['load'],int(r['rep']))
def measures(rows):
    num=lambda name:np.array([float(x[name]) for x in rows])
    successes=np.array([int(x['reached']=='True') for x in rows])
    seconds=num('stop')
    assert np.max(seconds)<1.3501 and np.allclose(seconds[successes==0],1.35,atol=4e-5)
    flags=dict(approach=successes,pinch=(num('opp_longest_ms')>=10).astype(int),
                overlap=(num('max_depth')>.25).astype(int))
    values=dict(time_ms=1000*seconds,peak_N=num('any_peak_N'),stair_N=num('stair_peak_N'),
                wing_N=num('hopper_peak_N'),slip_mJ=num('any_slip_mJ'),hz_measured=num('mean_hz'),
                peak_torque_Nmm=num('torque_Nmm'),stair_closing_mm_s=num('stair_closing_mm_s'))
    return flags,values
def stats(rows):
    flags,values=measures(rows)
    out=dict(n=len(rows),**{k:int(v.sum()) for k,v in flags.items()})
    for name,x in values.items():
        for key,pct in [('median',50),('p95',95),('max',100)]:
            out[name+'_'+key]=round(float(np.percentile(x,pct)),6)
    for region in ['stair','hopper','pair','fixed']:
        out[region+'_led']=sum(r['any_peak_N']==r[region+'_peak_N'] for r in rows)
    assert sum(out[r+'_led'] for r in ['stair','hopper','pair','fixed'])==len(rows)
    return out
def draws():
    rng=np.random.default_rng(1742301)
    n=20000
    return (np.arange(9)[None,:,None]*15 + rng.integers(0,15,(n,9,15))).reshape(n,-1)
def paired(a,b,replicates):
    # Each stratum is a fixed model x load. Use the same selected seeds under both profiles.
    fa,va=measures(a)
    fb,vb=measures(b)
    for k in [*fa,'time_ms','peak_N','stair_N','wing_N','slip_mJ','stair_closing_mm_s']:
        if k in fa:
            diff=(fb[k]-fa[k])*100
            fn=np.mean
        else:
            diff=vb[k]-va[k]
            fn=np.median
        if np.any(diff):
            lo,hi=np.percentile(fn(diff[replicates],axis=1),[2.5,97.5])
            bounds={'lo95':round(lo,6),'hi95':round(hi,6)}
        else:bounds={'lo95':'','hi95':''}
        yield dict(metric=k,increased=int((diff>0).sum()),same=int((diff==0).sum()),decreased=int((diff<0).sum()),
                   delta=round(float(fn(diff)),6),**bounds)
def analyze(stems):
    panels=defaultdict(dict)
    for name in stems:
        for r in read(name):
            label=(float(r['us']),r['face'],speed(r)); grp=panels[label]
            assert key(r) not in grp and r['status']=='0'
            grp[key(r)]=r
    ref=panels[(31.25,'base','18')]
    assert len(ref)==len({r['seed']for r in ref.values()})==len({r['pose']for r in ref.values()})==135
    codes=sorted(ref)
    assert codes==[(i,j,r)for i in [61,121,3661]for j in ['last2','pile','solo']for r in range(15)]
    reps=draws()
    results=[];changes=[]
    for (us,f,hz),g in sorted(panels.items()):
        assert set(g)==set(codes)
        for k,r in g.items():
            assert all(r[j]==ref[k][j]for j in ['pose','seed','case','load','rep','dx','dz','delay','left_bias','right_bias'])
        allrows=[g[k] for k in codes]
        base=[panels[(us,f,'18')][k]for k in codes]
        fields=dict(step_us=us,surface=f,program=hz)
        results.append(dict(**fields,group='all',value='all',**stats(allrows)))
        for name in ['case','load']:
            for val in sorted({r[name]for r in allrows}):
                results.append(dict(**fields,group=name,value=val,**stats([r for r in allrows if r[name]==val])))
        if hz!='18':
            changes.extend(dict(**fields,reference=f+'_18',**t)for t in paired(base,allrows,reps))
        if f=='both'and hz=='18':
            changes.extend(dict(**fields,reference='base_18',**t)for t in paired([panels[(us,'base','18')][k]for k in codes],allrows,reps))
    return results,changes
if __name__=='__main__':
    stats_rows,comparisons=analyze(sys.argv[1:]or ['main','fine','ramp','check'])
    for r in stats_rows:
        if r['group']=='all':print(*(r[k] for k in 'step_us surface program approach pinch overlap time_ms_median peak_N_median peak_N_p95 stair_N_median slip_mJ_median'.split()))
    if not sys.argv[1:]:
        write('results',stats_rows)
        write('changes',comparisons)

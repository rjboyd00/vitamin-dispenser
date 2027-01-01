"""Conservative per-pile measurements. All outcomes are computed on scheduled starts."""
from pathlib import Path
from collections import defaultdict,Counter
import csv,json
ROOT=Path(__file__).resolve().parents[1]
FIELDS='passed all_flat all_held all_upstream raw clean warning overlap stalled empty multiple pending follower_touch'.split()
SUMS='attempted exits singles good flat held upstream entered risky hit flat_alone cross failed_flat dry guardable'.split()
def read(tag):
    path,=(ROOT/'results').glob(tag+'_2*.csv')
    with path.open() as f:
        for r in csv.DictReader(f):
            yield {k:v if k in ['design','case','pill','drum','signature','status','crossings'] else float(v) if '.' in v or 'e' in v.lower() else int(v) for k,v in r.items()}

def assess(t):
    single=t['drops']==1 and t['status']=='complete'
    valid=t['seat']>=0
    flat=valid and t['settled_ms']>=20
    closed=t['guard_deg']>=45
    guarded=closed and t['clearmin']>=.25 and t['other_hit']==0
    behind=closed and t['gapmin']>=0
    ok=single and flat and t['seat']==t['exited'] and t['clean'] and max(t['peak_mm'],t['settle_mm'])<=.25
    return dict(singles=int(single),good=int(ok and guarded),flat=int(flat),held=int(flat and guarded),upstream=int(flat and guarded and behind),
                entered=int(flat and closed and t['gapmin']<0),risky=int(flat and closed and t['clearmin']<.25),
                hit=int(flat and closed and t['other_hit']),flat_alone=int(ok),cross=int(valid and t['gap0']<0),
                guardable=int(flat and closed),failed_flat=int(valid and not flat),
                dry=int(t['status']=='complete' and t['drops']==0 and t['on_stair']==0 and t['in_stage']>0))
def summarize(tag,g):
    a=g[0]
    assert [r['turn']for r in g]==list(range(1,len(g)+1))
    assert a['cycles']==8 and (len(g)==8 or g[-1]['status']=='stall')
    assert all(t['status']=='complete' for t in g[:-1])
    assert all(t['status'] in ['complete','stall'] and t['initial_mm']==0 and t['case']=='low23_quiet' for t in g)
    assert all(t['gapmin']<=t['gap0']+1e-6 and t['clearmin']<=t['clear0']+1e-6 for t in g)
    assert all(t['status']=='stall' or t['guard_deg']>=45 for t in g)
    assert all(bool(t['clean'])==(t['status']=='complete' and t['drops']==1 and not t['pending'] and max(t['pinch_ms'],t['feed_ms'],t['startup_ms'])<10) for t in g)
    assert len({r['exited']for r in g if r['drops']==1})==sum(r['drops']==1 for r in g)
    vals=Counter()
    for r in g:vals.update(assess(r))
    peak=max(max(t['peak_mm'],t['settle_mm']) for t in g)
    data=dict(batch=tag,**{k:a[k] for k in ('design','signature','seed','pill','stock','us')},
         attempted=len(g),exits=sum(t['drops']for t in g),**vals,
         passed=int(vals['good']==8),all_flat=int(vals['flat']==8),all_held=int(vals['held']==8),
         all_upstream=int(vals['upstream']==8),raw=int(vals['singles']==8),clean=int(sum(t['clean'] for t in g)==8),
         warning=int(any(max(t['pinch_ms'],t['feed_ms'],t['startup_ms'])>=10 for t in g)),
         overlap=int(peak>.25),stalled=int(g[-1]['status']=='stall'),
         empty=int(any(not t['drops'] and t['status']=='complete' for t in g)),
         multiple=int(any(t['drops']>1 for t in g)),pending=int(any(t['pending']for t in g)),
         follower_touch=int(vals['hit']>0),max_overlap_mm=peak,peak_support_N=max(r['support_peak'] for r in g))
    assert not data['passed'] or (data['clean'] and not data['warning'] and not data['overlap'] and not data['follower_touch'])
    return data
def batch_rows(tag,packs,names,step):
    group=defaultdict(list)
    lookup={p['seed']:p for p in packs}
    for t in read(tag):
        p=lookup[t['seed']]
        assert t['signature']==p['signature'] and t['pill']==p['pill'] and len(p['q'])==t['stock'] and t['us']==step
        group[t['design'],t['seed']].append(t)
    assert set(group)=={(k,s) for k in names for s in lookup}
    return [summarize(tag,g) for g in group.values()]
def total(rows):
    assert len(rows)==len(set(r['signature'] for r in rows))
    return dict(n=len(rows),**{k:sum(r[k] for r in rows)for k in FIELDS+SUMS})
def split(rows):
    d=defaultdict(list)
    for r in rows:d[r['design']].append(r)
    return d

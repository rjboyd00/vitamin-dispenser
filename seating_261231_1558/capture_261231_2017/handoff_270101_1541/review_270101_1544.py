"""Report paired ramp comparisons. Run without arguments for the original panel, then use 0 or 1 for fresh sweeps."""
import sys, csv, gzip, json, collections
from pathlib import Path
from itertools import chain
import numpy as np
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'clearance_270101_1532'
DOSE=ROOT.parent/'double_stop_270101_1503'
sys.path.insert(0,str(DOSE))
from summary_270101_1520 import paired, validate, summary
def read(p,stem):
    path,=p.glob(stem+'_*.csv.gz')
    with gzip.open(path,'rt')as f:
        for row in csv.DictReader(f):
            assert None not in row and None not in row.values()
            yield row
def key(t):
    return (int(t['case']),t['load'],int(t['rep']))
def panel(src):
    out=collections.defaultdict(dict)
    for t in src:
        d=out[t['arm']]
        k=key(t)
        assert k not in d and t.get('solver_code','0')=='0' and t.get('unresolved','False')=='False'
        d[k]=t
    return out
def write(name,rows):
    with (ROOT/(name+'.csv')).open('x',newline='')as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def reduce(name,g):
    out=[]
    for a,rs in g.items():
        for load in ['all','solo','last2','pile']:
            group=[r for r in rs.values()if load=='all'or r['load']==load]
            data=summary(name,a,'load',load,group)
            data.update(short_of_stop=sum(t.get('short')=='True'for t in group),
                empty_turn=sum(int(t['turn'])>=0 and int(t['lower'])==0 for t in group),
                first_exit_median_s=round(float(np.median([float(t['first_fall'])for t in group if t['counted_one']=='True'])),4)
                    if any(t['counted_one']=='True'for t in group)else '',
                request_median_s=round(float(np.median([.01*int(t['end'])for t in group])),4))
            out.append(data)
    return out
def contrast(name,g):
    checks=list(paired(name,g,'sweepV75','shallow','model'))
    if 'flush'in g:
        checks.extend(paired(name,g,'sweepV75','flush','model'))
        checks.extend(paired(name,g,'shallow','flush','model'))
    return checks
def trace(tag,final):
    out=[]
    for load in ['all','solo','last2','pile']:
        g=[r for r in final.values()if load=='all'or r['load']==load]
        blocked=[r for r in g if r['reason']!='turn' and r['reason']!='no_seen']
        causes=collections.Counter(r['reason']for r in g)
        assert set(causes)<=set('turn no_seen beam both jaw veto'.split())
        out.append(dict(arm=tag,load=load,n=len(g),**{k:causes[k]for k in 'turn no_seen beam both jaw veto'.split()},
            after_check=sum(int(t['seen'])>int(t['h'])for t in g),blocked=len(blocked),
            leader_tilt_above75=sum(float(t['lead_tilt'])>75 for t in blocked),
            follower_on_ray=sum(t['follower_hit']=='True'for t in blocked),
            leader_floor_contact=sum('floor'in t['lead_contact']for t in blocked),
            immediate_center_only=sum(t['lead_rays']=='C'for t in blocked),
            two_centers=sum(int(t['pocket_n'])>=2 for t in blocked)))
    return out
def archives():
    base=panel(read(DOSE,'wing'))['sweepV75']
    ramp=panel(read(ROOT,'all'))['shallow']
    g={'sweepV75':base,'shallow':ramp}
    validate(g,801,2)
    decisions=list(read(OLD,'veto'))
    assert len(decisions)==2378 and {key(t)for t in decisions}==base.keys()
    for r in decisions:
        assert all(base[key(r)][k]==r[k]for k in 'seed pose us seen turn end safe_check counted_one lower'.split())
    final=panel(r for r in decisions if r['last']=='True')['sweepV75']
    assert final.keys()==base.keys()
    a=trace('sweepV75',final)
    b=trace('shallow',{k:{**r,**{name[5:]:v for name,v in r.items()if name.startswith('last_')}} for k,r in ramp.items()})
    write('checks_270101_1544',a+b)
    pilot=panel(read(OLD,'mouth'))['sweepV75']
    learn={k[0]for k in pilot}
    assert len(learn)==24 and len(pilot)==72
    totals=[]
    comparisons=[]
    for tag,cut in [('all',lambda k:True),('development',lambda k:k[0]in learn),('held',lambda k:k[0]not in learn)]:
        group={a:{k:r for k,r in d.items()if cut(k)}for a,d in g.items()}
        totals.extend(reduce(tag,group))
        comparisons.extend(contrast(tag,group))
    write('original_270101_1544',totals)
    write('original_changes_270101_1544',comparisons)
    screen=[]
    for stem,num in [('mouth',16),('time',14),('gap',10),('phase',12),('extra',8)]:
        h=panel(read(ROOT if stem=='extra'else OLD,stem))
        assert len(h)==num
        validate(dict(control=pilot,**h),72,num+1)
        for arm,reference in g.items():
            if arm in h:
                for k,t in h[arm].items():
                    assert all(t[u]==v for u,v in reference[k].items()if u in t),(stem,k)
        screen.extend(reduce(stem,h))
    write('screen_270101_1544',screen)
def fresh(rep):
    sets=[read(ROOT,'fresh'+str(j))for j in range(rep+1)]
    g=panel(chain.from_iterable(sets))
    validate(g,267*(rep+1),3)
    current={k[0]for k in g['sweepV75']}
    original=list(read(ROOT,'all'))
    assert current=={key(r)[0]for r in original}
    assert not({r['seed']for r in original}&{t['seed']for t in g['sweepV75'].values()})
    tag='through'+str(rep)
    write(tag+'_270101_1544',reduce(tag,g))
    write(tag+'_changes_270101_1544',contrast(tag,g))
if __name__=='__main__':
    if len(sys.argv)==1:archives()
    else:fresh(int(sys.argv[1]))


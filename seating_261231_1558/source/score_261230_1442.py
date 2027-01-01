"""Do all primary comparisons per original pile, including first-turn interruptions."""
import csv,glob,json,math
from datetime import datetime
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def stamp():return datetime.now().strftime('%y%m%d_%H%M')
def grouped(rows,*fields):
    d=defaultdict(list)
    for r in rows:d[tuple(r[k] for k in fields)].append(r)
    return d
def dump(name,items):
    with (ROOT/'analysis'/name).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def load(tag):
    path,=(ROOT/'results').glob(tag+'_2*.csv')
    with path.open() as f:return list(csv.DictReader(f))
def sequence(tag,rs):
    r=rs[0]
    scheduled=int(r['cycles'])
    assert [int(x['turn']) for x in rs]==list(range(1,len(rs)+1))
    assert len(rs)==scheduled or rs[-1]['status']!='complete'
    assert all(x['status']=='complete' for x in rs[:-1])
    assert all(x['signature']==r['signature'] for x in rs)
    assert all(not int(x['pending']) for x in rs)
    assert all(int(x['clean'])==int(x['status']=='complete' and x['drops']=='1' and float(x['pinch_ms'])<10) for x in rs)
    ids=[x['exited'] for x in rs if x['exited']!='-1']
    assert len(set(ids))==len(ids)
    empty=[x['status']=='complete' and int(x['drops'])==0 for x in rs]
    successes=sum(int(x['clean']) for x in rs)
    stalled=any(x['status']=='stall' for x in rs)
    return dict(batch=tag,case=r['case'],design=r['design'],us=float(r['us']),pill=r['pill'],seed=int(r['seed']),
        signature=r['signature'],stock=int(r['stock']),cycles=scheduled,zones=r['zones'],pad_e=float(r['pad_e']),
        pad_mu=float(r['pad_mu']),pad_k=float(r['pad_k']),pad_rr=float(r['pad_rr']),turns=len(rs),
        good=successes,passed=int(successes==scheduled),ordered=int(sum(int(x['ordered']) for x in rs)==scheduled),
        first=int(r['clean']),stall=int(stalled),stop=int(rs[-1]['status']!='complete'),
        flag=int(any(float(x['pinch_ms'])>=10 for x in rs)),n_flags=sum(float(x['pinch_ms'])>=10 for x in rs),
        multi=sum(int(x['drops'])>1 for x in rs),miss=sum(empty),dry=int(any(empty)),empty_pair=int(all(empty) and len(rs)>=2),
        before_lip=sum(e and x['first_lip']=='-1' for e,x in zip(empty,rs)),touched=int(any(float(x[f'Ns{j}'])>0 for x in rs for j in r['zones'])),
        overlap=max(float(x['peak_mm']) for x in rs),rotor=max(float(x['rotor_mm']) for x in rs),
        force=max(float(x['peak_opposed_N']) for x in rs))
def sequences(tag):
    g=grouped(load(tag),'case','design','us','pill','seed')
    return [sequence(tag,rs) for rs in g.values()]
def totals(seq):
    return dict(starts=len(seq),**{k:sum(s[k] for s in seq) for k in 'passed first ordered turns good miss dry empty_pair before_lip stall stop flag n_flags multi touched'.split()},
        overlap=max(s['overlap'] for s in seq),rotor=max(s['rotor'] for s in seq),force=max(s['force'] for s in seq))
def summary(seq,fields='batch design us case'):
    return [dict(zip(fields.split(),key),**totals(v)) for key,v in grouped(seq,*fields.split()).items()]
def select(seq,**params):return [s for s in seq if all(s[k]==v for k,v in params.items())]
def paired(first,second,field):
    m,n=[{(s['seed'],s['pill']):s for s in g} for g in [first,second]]
    assert m.keys()==n.keys() and len(m)==len(first)==len(second)
    diff=defaultdict(list)
    for key in sorted(m):
        assert m[key]['signature']==n[key]['signature']
        diff[key[0]].append(n[key][field]-m[key][field])
    a=np.array(list(diff.values()),float)
    means=a.mean(1)
    boot=np.random.default_rng(81763).choice(means,(20000,len(means))).mean(1)
    lo,hi=np.percentile(boot*100,[2.5,97.5])
    return dict(metric=field,starts=len(m),up=int((a>0).sum()),down=int((a<0).sum()),
        pp=round(100*a.mean(),3),low=round(lo,3),high=round(hi,3))
if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:
        for item in summary(sequences(tag)):
            print(item['case'].ljust(18),*[item[k] for k in 'us starts passed stall miss empty_pair flag touched'.split()])

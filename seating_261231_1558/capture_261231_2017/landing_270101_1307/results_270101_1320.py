"""Paired changes, stratified by the three templates. Original strict score and independent veto checks."""
import numpy as np,csv,gzip,sys
from pathlib import Path
from collections import defaultdict,Counter
here=Path(__file__).resolve().parent
def load(stem,n,old=False):
    base=here.parent/'clutch_270101_1243'if old else here
    p,=base.glob(stem+'_*.csv.gz')
    with gzip.open(p,'rt')as f:rows=list(csv.DictReader(f))
    assert len(rows)==n,(stem,len(rows))
    if old:
        rows=[r for r in rows if r.get('fixed')=='True'or r.get('option')=='shared']
        assert len(rows)==432
        for r in rows:r['arm']='reference'
    return rows
keys='counted_one seat intact_check passed no_warning_one inhibit empty mult early stall pinch_flag overlap_flag unsafe_command below_stairs unresolved trip gapfault'.split()
def status(r):
    t=lambda k:int(r.get(k)=='True')
    out={k:t(k) for k in keys}
    out['empty']=int(int(r['turn'])>=0 and not int(r['lower']) and not t('unresolved'))
    out['mult']=int(int(r['lower'])>=2)
    out['gapfault']=int(int(r['turn'])>=0 and float(r['gap_turn'])>=3.5)
    out['passed']=int(t('safe_check')if 'safe_check'in r else t('intact_check'))
    assert int(r['lower'])==int(r['extra'])+int(r['exits'])
    if out['passed']:assert all(out[k]for k in ('counted_one','intact_check','seat'))and not any(out[k]for k in ('unsafe_command','trip','mult','early','below_stairs','overlap_flag','pinch_flag'))
    return np.array([out[k]for k in keys],np.int16)
def group(rows,key):
    d=defaultdict(list)
    for r in rows:d[r[key]].append(r)
    return d
def totals(name,arm,load,rs):
    a=np.stack([status(r)for r in rs])
    return dict(panel=name,arm=arm,load=load,n=len(rs),models=len(group(rs,'case')),**dict(zip(keys,a.sum(0))),
        peak_opposing_ms=max(float(r['opposing_ms'])for r in rs),
        vetoes=sum(int(r.get('fast_denials',0)) for r in rs),
        seen_but_not_crossed=sum(r.get('no_cross_turn')=='True'for r in rs),
        missed_beam=sum(int(r['seen'])<0 for r in rs),
        touch45=sum(r['contact_45']=='True'for r in rs)if 'contact_45'in rs[0]else '')
def diff(name,orig,after):
    right={r['seed']:r for r in after}
    assert len(right)==len(after)==len(orig)==len(group(orig,'seed'))
    bymodel=defaultdict(list)
    for a in orig:
        b=right[a['seed']]
        assert all(a[k]==b[k] for k in 'case shape load rep us stress pose dx dz delay left_bias right_bias insert'.split())
        bymodel[a['insert'],a['case']].append(status(b)-status(a))
    raw=np.array(list(bymodel.values()))
    effect=raw.mean(1)
    families=np.array([p[0] for p in bymodel])
    rng=np.random.default_rng(86752123)
    boot=0
    for fam in sorted(set(families)):
        u=effect[families==fam]
        boot+=rng.multinomial(len(u),np.ones(len(u))/len(u),size=30000)@u
    low,high=np.percentile(boot*100/len(effect),[2.5,97.5],axis=0)
    for j,k in enumerate(keys):
        yield dict(panel=name,before=orig[0]['arm'],after=after[0]['arm'],measure=k,n=len(orig),models=len(effect),
            gains=int((raw[:,:,j]>0).sum()),losses=int((raw[:,:,j]<0).sum()),delta_pp=round(100*effect[:,j].mean(),3),
            low=round(low[j],3),high=round(high[j],3))
def summaries(groups):
    tables=[];contrasts=[]
    for name,rs in groups.items():
        arms=group(rs,'arm')
        for arm,rows in arms.items():
            for l,sub in [('all',rows),*group(rows,'load').items()]:
                d=totals(name,arm,l,sub);tables.append(d)
                if l=='all':print(name,arm,*[d[k]for k in ['n','counted_one','seat','passed','pinch_flag','stall','trip','unsafe_command','peak_opposing_ms','vetoes']])
        if 'reference'in arms and name not in ['platform','slope']:
            pairs=[('reference',j) for j in arms if j!='reference']
            if 'settle'in arms:pairs += [('zeroed','settle'),('settle','settle_limit'),('settle_limit','local'),('zeroed','local')]
            for x,y in pairs:
                if x in arms and y in arms:contrasts.extend(diff(name,arms[x],arms[y]))
    return tables,contrasts
def write(name,rows):
    with (here/name).open('x')as out:
        w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=='__main__':
    sets={n:load(n,m) for n,m in dict(platform=1080,stop=1080,slope=1296,delay=864).items()}
    a=load('shared',864,True)
    b=load('holdout',1296,True)
    for name in ('platform','slope'):
        old={r['seed']:r for r in a}
        rows=group(sets[name],'arm')['reference']
        assert len(rows)==108
        for r in rows:
            q=old[r['seed']]
            assert all(r[k]==q[k]for k in (r.keys()&q.keys())-{'arm'})
    for name,groupname,refgroup in [('stop','flat','platform'),('delay','zeroed','slope')]:
        old={r['seed']:r for r in sets[refgroup]if r['arm']==groupname}
        for r in group(sets[name],'arm')[groupname]:
            q=old[r['seed']]
            assert all(r[k]==q[k]for k in q.keys()&r.keys())
    z=load('calibration',864)
    for label,src in [('A',a),('B',b)]:
        sets[label]=src+[r for r in z if r['us']==src[0]['us']]
    sets['catch']=load('catch',72)+load('catchup',24)
    sets['C']=load('transfer',1080)+load('pace',1080)
    if 'prior'not in sys.argv:sets['C']+=load('local',540)
    if 'complete'in sys.argv:
        sets['D']=load('fresh',648)
        sets['stress']=load('stress',360)
        seen=set()
        for name in 'ABCD':
            cases=set(group(sets[name],'case'))
            assert not seen&cases
            seen|=cases
        assert len(seen)==168
    tables,comparisons=summaries(sets)
    if 'complete'in sys.argv:
        write('conditions_270101_1320.csv',tables)
        write('paired_270101_1320.csv',comparisons)
    else:
        for r in comparisons:
            if r['measure'] in ('passed','counted_one')and r['before']=='reference':print(*r.values())


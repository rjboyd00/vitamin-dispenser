"""Regenerate the paired summaries with assertions enabled. Never use the numerical seed as a unique trial key."""
import csv, gzip
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
STAMP='270101_1520'
rng=np.random.default_rng(202701011520)
DRAWS=20000
def groups(rows,key):
    d=defaultdict(list)
    for t in rows:d[key(t)].append(t)
    return d
def save(stem,rows):
    with (HERE/f'{stem}_{STAMP}.csv').open('x',newline='')as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
def load(stems,n,arms,archive=False,us=None):
    by_name={}
    for stem in stems.split():
        p,=HERE.glob(stem+'_*.csv.gz')
        with gzip.open(p,'rt')as f:
            for r in csv.DictReader(f):
                if us is not None and float(r['us'])!=us:continue
                assert int(r.get('status',r.get('solver_code')))==0
                assert r.get('unresolved','False')=='False'
                k=(r['case'],r['load'],r['rep'],r['face']if archive else 'x')
                a=by_name.setdefault(r['arm'],{})
                assert k not in a
                a[k]=r
    validate(by_name,n,arms)
    return by_name
def validate(panel,n,arms):
    assert len(panel)==arms and all(len(rows)==n for rows in panel.values())
    base=next(iter(panel.values()))
    for arm,rows in panel.items():
        assert base.keys()==rows.keys(),arm
        for key,r in rows.items():
            control=base[key]
            ks='case shape load rep seed pose'.split()
            if control['stress']==r['stress']:
                ks+='delay dx dz left_bias right_bias dy uz dy2 uz2 cal_l cal_r'.split()
            assert all(r.get(k)==control.get(k) for k in ks),(key,arm)
def scores(r):
    f=lambda k:r.get(k)=='True'
    if 'reached' in r:
        flags=dict(approach=f('reached'),overlap=float(r['max_depth'])>.25,pinch=float(r['opp_longest_ms'])>=10)
    else:
        flags=dict(single=f('counted_one'),full=f('safe_check'),double=int(r['lower'])>1,
          two_at_turn=f('double_seated'),withheld=int(r['turn'])<0,undetected=int(r['seen'])<0,
          stall=f('stall'),trip=f('trip'),unsafe=f('unsafe_command'),pinch=f('pinch_flag'),
          overlap=f('overlap_flag'),high_roll=f('high_roll'),flat=f('flat_exit'),
          clean_single=f('no_warning_one'))
    return {k:int(v) for k,v in flags.items()}
def summary(tag,arm,field,key,g):
    marks=[scores(t)for t in g]
    z={k:sum(v[k]for v in marks)for k in marks[0]}
    result=dict(panel=tag,design=arm,group=field,value=key,us=g[0]['us'],n=len(g),
                models=len(set(r['case']for r in g)),unique_seeds=len(set(r['seed']for r in g)),**z)
    for k in ('any_peak_N','any_slip_mJ','stair_peak_N','hopper_peak_N','opp_peak_N','tracking_mm'):
        vals=[float(v[k]) for v in g if v.get(k)]
        for j,q in [('median',50),('p95',95),('max',100)]:
            result[k+'_'+j]=round(float(np.percentile(vals,q)),6) if vals else ''
    return result
def describe(tag,panel,out):
    for arm,trial in panel.items():
        out.append(summary(tag,arm,'all','all',list(trial.values())))
        for f in ('case','shape','load'):
            for k,g in sorted(groups(trial.values(),lambda t:t[f]).items()):
                out.append(summary(tag,arm,f,k,g))
def paired(tag,panel,A,B,unit):
    a,b=panel[A],panel[B]
    keys=sorted(a)
    # Resample all 9 observations per model together or group identical error seeds
    # within a fixed model and identical load combination.
    if unit=='model':
        chunks=[list(groups(keys,lambda key:key[0]).values())]
    else:
        cells=groups(keys,lambda k:(k[0],a[k]['seed'])).values()
        chunks=list(groups(cells,lambda g:(g[0][0],tuple(sorted(k[1]for k in g)))).values())
    fields=list(scores(a[keys[0]]))
    delta={k:np.array(list(scores(b[k]).values()))-np.array(list(scores(a[k]).values())) for k in keys}
    draws=np.zeros((DRAWS,len(fields)))
    for block in chunks:
        cluster=np.array([np.sum([delta[k]for k in g],axis=0)for g in block])
        n=len(cluster)
        draws+=rng.multinomial(n,np.full(n,1/n),size=DRAWS)@cluster
    matrix=np.array(list(delta.values()))
    rate=matrix.mean(0)*100
    low,high=np.percentile(draws*100/len(keys),[2.5,97.5],axis=0)
    for j,k in enumerate(fields):
        yield dict(panel=tag,control=A,test=B,unit=unit,n=len(keys),clusters=sum(map(len,chunks)),
                   outcome=k,plus=int((matrix[:,j]>0).sum()),minus=int((matrix[:,j]<0).sum()),
                   change=round(rate[j],4),lower95=round(low[j],4),upper95=round(high[j],4))
    # Independent draws of whole clusters for medians. All clusters in a stratum have equal size.
    fields=['any_peak_N','stair_peak_N','hopper_peak_N','any_slip_mJ']
    d={k:[float(b[k][f])-float(a[k][f])for f in fields]for k in keys}
    values=[np.asarray([[d[k]for k in g]for g in chunk])for chunk in chunks]
    med=[]
    for _ in range(DRAWS//250):
        pieces=[s[rng.integers(len(s),size=(250,len(s)))].reshape(250,-1,len(fields))for s in values]
        med.append(np.median(np.concatenate(pieces,axis=1),axis=1))
    low,high=np.percentile(np.concatenate(med,axis=0),[2.5,97.5],axis=0)
    matrix=np.asarray(list(d.values()))
    for j,k in enumerate(fields):
        yield dict(panel=tag,control=A,test=B,unit=unit,n=len(keys),clusters=sum(map(len,chunks)),
                   outcome='median_difference_'+k,plus=int((matrix[:,j]>0).sum()),minus=int((matrix[:,j]<0).sum()),
                   change=round(np.median(matrix[:,j]),6),lower95=round(low[j],6),upper95=round(high[j],6))

def main(include_faces=True):
    full,fish,ci=[],[],[]
    regress=load('replay seven retry',7,14,archive=True)
    develop=load('learn walls stroke timing',60,36)
    wider=load('family saddle wing'+(' faces'if include_faces else ''),801,11 if include_faces else 7)
    challenge=load('drift',90,8)
    confirm=load('unseen arrival',240,6)
    fine=load('precise tight',90,6)
    small={a:{k:r for k,r in rows.items() if int(k[2])<15}for a,rows in confirm.items()}
    validate(dict(small,**{'fine_'+a:rows for a,rows in fine.items()}),90,12)
    for a,b in [('G177','same'),('twin','parkV')]:
        for k,t in develop[a].items():
            u=develop[b][k]
            assert all(t[j]==u[j]for j in t.keys()&u.keys()-{'arm'}),(a,b,k)
    oil=load('long spring',135,7)
    extreme1=load('repeat',11,7,us=15.625)
    extreme2=load('repeat',11,7,us=7.8125)
    extreme0={a:{k:r for k,r in rows.items() if k in extreme1[a]}for a,rows in oil.items()}
    validate({str(i)+a:d for i,g in enumerate([extreme0,extreme1,extreme2]) for a,d in g.items()},11,21)
    panels={'replay':regress,'learn':develop,'family':wider,'challenge':challenge,'caplets':confirm,
            'matched':small,'fine':fine}
    for tag,panel in panels.items():describe(tag,panel,full)
    for tag,panel in [('fish',oil),('stress1',extreme0),('stress2',extreme1),('stress3',extreme2)]:
        describe(tag,panel,fish)
    for tag in ('family','caplets','matched','fine'):
        g=panels[tag]
        for a,b in [('base','twin'),('base','sweepV75'),('G177','twin'),('twin','sweepV75'),('sweepV','sweepV75'),('twin173','twin')]:
            ci.extend(paired(tag,g,a,b,'model' if tag=='family'else 'seed'))
    if include_faces:
        for a,b in [('sweepV75','stair'),('sweepV75','wing'),('sweepV75','both'),('stair','friction')]:
            ci.extend(paired('family',wider,a,b,'model'))
    for a,b in [('base','stair'),('base','wing'),('base','both'),('stair','friction'),('base_spring','both_spring')]:
        ci.extend(paired('fish',oil,a,b,'seed'))
    n=sum(len(v) for tag,p in panels.items()if tag!='matched'for v in p.values())
    m=sum(len(v) for p in (oil,extreme1,extreme2)for v in p.values())
    print('Full-cycle rows',n,'approach only',m,'total',n+m)
    assert n==(13769 if include_faces else 10565) and m==1099
    for r in ci:
        if r['outcome'] in ['full','single','median_difference_any_peak_N'] and r['test']in ('sweepV75','both','both_spring','friction') and r['control']!='sweepV':
            print(*(round(r[k],3)if isinstance(r[k],float)else r[k] for k in ('panel','control','test','outcome','change','lower95','upper95')))
    if include_faces:
        save('cycles',full)
        save('approach',fish)
        save('paired',ci)
if __name__=='__main__':main()


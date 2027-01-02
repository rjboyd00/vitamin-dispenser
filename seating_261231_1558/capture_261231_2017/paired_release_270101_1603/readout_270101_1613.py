"""Standalone checks of the paired ledgers. All rates use attempts as the denominator."""
import csv,gzip,collections
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
def read(name):
    p,=HERE.glob(name+'_??????_????.csv.gz')
    with gzip.open(p,'rt')as f:return list(csv.DictReader(f))
def save(name,rows):
    with (HERE/(name+'_270101_1613.csv')).open('x',newline='')as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def key(r):return (int(r['case']),r['load'],int(r['rep']),float(r['us']))
def by(rows,fun):
    result=collections.defaultdict(list)
    for r in rows:result[fun(r)].append(r)
    return result
def val(r,k):return int(r[k]=='True')
def metrics(r):
    flags={k:val(r,k) for k in ('detected','command','one','identity','motor','pulse','interlock','screen','flat','trip','pinch','overlap')}
    n=int(r['holes'])
    flags.update(multi=n>1,wrong_pass=bool(flags['interlock'] and n!=1),passed_multi=bool(flags['interlock']and n>1),
        missed_single=flags['one']and not flags['interlock'],no_command=not flags['command'],
        cmd_empty=flags['command']and not n,unresolved=int(r['code'])!=0,occupied_twice=int(r['pocket'])>=2)
    assert flags['flat']<=flags['screen']<=flags['one']
    # Independent replay of the detector from all nonzero samples.
    signal={int(k):int(v)for k,v in (part.split('.')for part in r['wave'].split())}
    blocked=sorted(signal)
    ok=bool(flags['command'] and blocked and len(blocked)<39
        and blocked[-1]-blocked[0]==len(blocked)-1
        and min(blocked)-20*int(r['tick'])>=80 and max(blocked)-20*int(r['tick'])<=2000
        and all(not (v&(v+(v&-v)))for v in signal.values())
        and blocked[-1]+40<20*int(r['end']))
    assert ok==bool(flags['pulse']),(key(r),r['arm'],r['dark_ms'])
    return {k:int(v)for k,v in flags.items()}
def panel(rows,n,armkey='arm',expected=4):
    out={}
    for arm,group in by(rows,lambda r:r[armkey]).items():
        block={key(r):r for r in group}
        assert len(group)==len(block)==n,(arm,len(group),n)
        out[arm]=block
    assert len(out)==expected
    base=next(iter(out.values()))
    match='shape seed launch pose signals stress out_y out_z dx dz left_bias right_bias delay'.split()
    for a in out.values():
        assert a.keys()==base.keys()
        for k,r in a.items():
            assert all(base[k][f]==r[f] for f in match),k
    if armkey=='arm':
        for k,a in out['slide90'].items():
            b=out['slide135'][k]
            assert all(a[j]==b[j]for j in ['command','pre','tick','pocket','angle_deg'])
    return out
def quantile(g,k,q=.5):
    a=[float(t[k])for t in g if t[k]!='']
    assert np.isfinite(a).all()
    return round(float(np.quantile(a,q)),7)if a else ''
def summary(tag,block):
    for arm,d in block.items():
        rows=list(d.values())
        memo={key(t):metrics(t)for t in rows}
        groups=[('all',rows),*by(rows,lambda r:r['load']).items(),*by(rows,lambda r:r['shape']).items()]
        for name,g in groups:
            start=dict(study=tag,arm=arm,subset=name,n=len(g),models=len(set(r['case']for r in g)))
            fields={k:sum(memo[key(t)][k] for t in g)for k in memo[key(g[0])]}
            h=[r for r in g if val(r,'one')]
            for k in ['release_N','release_Ns','delay_s','exit_speed','release_slip','peak_N','slip_mJ','depth_mm']:
                arr=h if k.startswith(('release','delay','exit')) else g
                fields[k+'_median']=quantile(arr,k)
                fields[k+'_p95']=quantile(arr,k,.95)
            yield dict(**start,**fields)
def differences(tag,block):
    rng=np.random.default_rng(202701011613)
    for old,new in [('park','moving'),('park','slide135'),('moving','slide135'),('slide90','slide135')]:
        a,b=block[old],block[new]
        cols=list(metrics(next(iter(a.values()))))
        model_ids=by(sorted(a),lambda item:item[0])
        assert len(set(map(len,model_ids.values())))==1
        delta=np.asarray([[[metrics(b[k])[col]-metrics(a[k])[col]for col in cols]for k in g]for g in model_ids.values()])
        n=len(model_ids)
        draws=rng.multinomial(n,np.ones(n)/n,size=20000)@delta.sum(1)*(100/len(a))
        for j,col in enumerate(cols):
            arr=delta[:,:,j];lo,hi=np.percentile(draws[:,j],[2.5,97.5])
            yield dict(study=tag,control=old,test=new,endpoint=col,n=len(a),models=n,
                gains=(arr>0).sum(),losses=(arr<0).sum(),delta=round(100*arr.mean(),3),lo=round(lo,3),hi=round(hi,3))
def catches(p):
    for arm,d in p.items():
        g=list(d.values())
        ok=[r for r in g if int(r['landed'])]
        bad=[t for t in g if not val(t,'pulse')]
        row=dict(arm=arm,n=len(g),models=len(set(t['case']for t in g)),plane=g[0]['plane'],landed=len(ok),
            confirmed=sum(metrics(t)['pulse']for t in g),single=sum(val(t,'one') for t in g),
            bad_multiple=sum(int(t['shadow_count'])>1 for t in bad),
            bad_long_one=sum(int(t['shadow_count'])==1 and float(t['dark_ms'])>=19.5 for t in bad),
            rim=sum(float(t['rim_N'])>0 for t in g),tray_warning=sum(float(t['landing_depth'])>.25 for t in g),
            solver_error=sum(int(t['code'])!=0 for t in g))
        for k in ('exit_speed','contact_speed','landing_N','combined_N','landing_depth','up_mm_s','landing_Ns','landing_work_mJ'):
            row[k]=quantile(ok,k);row[k+'_p95']=quantile(ok,k,.95)
        yield row
def run():
    arms=[];paired=[]
    for tag,stems,n in [('main',['screen','repeat'],801),('fine',['fine'],267),('challenge',['risk'],288)]:
        rows=sum([read(src) for src in stems],[])
        block=panel(rows,n)
        arms.extend(summary(tag,block));paired.extend(differences(tag,block))
        if tag=='main':
            chosen={k for k,r in block['moving'].items()if k[2]==0 and val(r,'one')and val(block['slide135'][k],'one')}
        if tag=='challenge':stress=block
    receivers=panel(read('catch')+read('heights'),91,'receiver',9)
    assert next(iter(receivers.values())).keys()==chosen
    check=panel(read('focus'),9)
    for arm,d in check.items():
        for k,r in d.items():
            if k[3]==62.5:assert r==stress[arm][k]
    save('summary',arms);save('paired',paired);save('receivers',list(catches(receivers)))
    save('escapes',[dict(arm=r['arm'],**{k:r[k]for k in ('case','shape','load','rep','us','code','tick','pocket','holes','shadow_count','dark_ms','overlap','pinch','interlock','wave')})
         for block in [stress,check]for d in block.values()for r in d.values()if int(r['holes'])>1 and (block is stress or float(r['us'])!=62.5)])
if __name__=='__main__':run()


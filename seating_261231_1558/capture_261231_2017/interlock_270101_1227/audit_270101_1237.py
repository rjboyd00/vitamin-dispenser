"""Aggregate requests, preserve controller vetoes, and check matches by pose and by error realization."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,gzip,math
import numpy as np
D=Path(__file__).resolve().parent

def load(name,n):
    f,=D.glob(name+'_*.csv.gz')
    with gzip.open(f,'rt')as h:r=list(csv.DictReader(h))
    assert len(r)==n,(name,n,len(r))
    for x in r:
        x['turning']=int(x['turn'])>=0
        x['resolved']=x['unresolved']=='False'
        if x['resolved']:
            assert x['turning'] != (x['inhibit']=='True')
            assert (x['double']=='True') == (int(x['exits'])>=2)
            assert (x['one']=='True') == (int(x['exits'])==1)
        if x['success']=='True':
            assert x['turning'] and x['resolved'] and all(x[k]=='True'for k in ('held','one','seat','target_exited'))
        x['extra']=x['success']=='True' and x.get('clip_possible')!='True' and x['unsafe_command']!='True' and x.get('high')!='True'
    return r

def select(rows,**kv):
    return [x for x in rows if all(x[k]==v for k,v in kv.items())]
def by(rows,k):
    g=defaultdict(list)
    for x in rows:g[x[k]].append(x)
    return g
def totals(g):
    w=[x for x in g if x['resolved']]
    t=[x for x in w if x['turning']]
    out=dict(n=len(g),numerical=len(g)-len(w),inhibited=len(w)-len(t),turned=len(t),
             zero_turn=sum(x['exits']=='0'for x in t),one=sum(x['one']=='True'for x in t),
             multiple=sum(x['double']=='True'for x in t),stall=sum(x['stall']=='True'for x in t),
             exits_without_turn=sum(not x['turning'] and int(x['exits'])>0 for x in w),
             strict=sum(x['success']=='True'for x in g),retry_any=sum(int(x['attempt'])>0 for x in g),
             retry_pass=sum(int(x['attempt'])>0 and x['success']=='True'for x in w),
             unsafe_flag=sum(x['unsafe_command']=='True'for x in g),pinch=sum(x['pinch_flag']=='True'for x in w),
             overlap=sum(x['overlap_flag']=='True'for x in w),warning_after_turn=sum(x['turning'] and not x['resolved'] for x in g),
             high=sum(x.get('high')=='True'for x in t)if 'high'in g[0]else '',
             clipping=sum(x.get('clip_possible')=='True'for x in g)if 'clip_possible'in g[0]else '',
             strict_extra=sum(x['extra']for x in g))
    assert out['zero_turn']+out['one']+out['multiple']==out['turned']
    return out

def paired(a,b):
    r={x['seed']:x for x in b}
    assert len(a)==len(r)==len(b)==len(set(x['seed']for x in a))
    sample=defaultdict(list);wins=lost=0
    for x in a:
        y=r[x['seed']]
        assert all(x[k]==y[k]for k in ('pose','us','load','case','stress','rep','left_bias','right_bias','delay','dx','dz'))
        diff=int(y['success']=='True')-int(x['success']=='True')
        sample[x['case']].append(diff)
        wins+=diff>0;lost+=diff<0
    assert len({len(v)for v in sample.values()})==1
    rng=np.random.default_rng(270101)
    model=np.array([np.mean(v) for v in sample.values()])
    lo,hi=np.percentile(rng.choice(model,size=(20000,len(model))).mean(1),[2.5,97.5])
    return dict(n=len(a),models=len(model),wins=wins,losses=lost,delta_pp=round(model.mean()*100,2),
                low=round(lo*100,2),high=round(hi*100,2))
def write(name,r):
    with (D/(name+'_270101_1237.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def main():
    first=load('recovery',560)+load('variants',400)
    panel=load('screen',1932)
    early=load('geometry',320)+load('hardware',160)
    narrow=load('narrow',264)
    val=load('challenge',1248)
    pkg=load('package',624+11*4*4)
    assert not {x['seed']for x in first+panel+narrow+early}&{x['seed']for x in val+pkg}
    for x in val:x['hardware']=x['arm']
    for x in panel:
        if x['arm']=='signal' and x['case'] in {a['case']for a in narrow}:
            narrow.append(dict(x,hardware='unfenced'))
    rows=[];bounds=[]
    for label,rs,k in [('two models',first,'arm'),('broad screen',panel,'arm'),('hardware',early,'hardware'),('width',narrow,'hardware')]:
        for group,ds in by(rs,k).items():
            rows.append(dict(panel=label,arm=group,**totals(ds)))
    allruns=val+pkg
    base=[x for x in allruns if x['us']=='62.5' and x['stress']=='1' and int(x['rep'])<4]
    prim=[x for x in base if x['load']!='mixed']
    for label,rs in [('new same shape',prim),('new mixed',select(base,load='mixed'))]:
        d=by(rs,'hardware')
        for group,ds in d.items():
            rows.append(dict(panel=label,arm=group,**totals(ds)))
        for a,b in [('center','raised'),('raised','Combined'),('center','Combined')]:
            bounds.append(dict(panel=label,reference=a,option=b,**paired(d[a],d[b])))
    narrow_bases={x['seed'] for x in prim if x['hardware']=='RearOnly'}
    a=[x for x in prim if x['seed']in narrow_bases]
    for arm,rs in by(a,'hardware').items():rows.append(dict(panel='11 narrow',arm=arm,**totals(rs)))
    for us,stress in [('62.5','1'),('125','1'),('62.5','2')]:
        subset=[x for x in allruns if x['us']==us and x['stress']==stress and x['case']in ('2074','9013') and x['load']!='mixed']
        for arm,rs in by(subset,'hardware').items():
            assert len(rs)==72
            rows.append(dict(panel=f'two new {us} stress {stress}',arm=arm,**totals(rs)))
    detail=[]
    for arm,rs in by(base,'hardware').items():
        for i,g in by(rs,'case').items():
            for l,sub in by(g,'load').items():
                assert len(sub)==4
                detail.append(dict(arm=arm,case=i,shape=sub[0]['shape'],load=l,**totals(sub)))
    write('outcomes',rows);write('difference',bounds);write('by_model',detail)
    print(len(rows),len(bounds),len(detail))
if __name__=='__main__':main()

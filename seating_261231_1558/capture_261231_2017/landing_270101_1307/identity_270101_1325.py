"""Keep mechanical and identity outcomes separate. Challenge cases are deliberate mixtures."""
from obstruction_270101_1323 import *
def report(r):
    i,j=int(r['case']),int(r['rep'])
    choices=np.random.default_rng(7753042+i*29+j).permutation([2074,12505,3661,12519])
    models=[i,*map(int,choices)]
    ids=[]if not r['lower_ids']else list(map(int,r['lower_ids'].split('|')))
    times=[]if not r['lower_s']else list(map(float,r['lower_s'].split('|')))
    assert len(times)==len(ids)==int(r['lower'])and (0 in ids)==(str(r['focal_lower'])=='True')
    return dict(case=i,rep=j,arm=r['arm'],seed=r['seed'],us=r['us'],pose=r['pose'],turn=r['turn'],
                start_order='|'.join(map(str,models)),crossings=len(ids),exit_order='|'.join(str(models[k])for t,k in sorted(zip(times,ids))),
                gap_ms=round(1000*(max(times)-min(times)),4)if len(times)==2 else '',
                mechanical=str(r['safe_check'])=='True',focal_pass=str(r['safe_check'])=='True'and ids==[0],
                wrong_single=ids!=[0]and len(ids)==1)
if __name__=='__main__':
    panel=new_panel()
    raw=metrics.load('obstacle',240)
    cases=sorted({(int(q['case']),int(q['rep']))for q in raw if int(q['lower'])>=2})
    assert len(cases)==3
    jobs=[(i,'mixed',rep,us,1)for i,rep in cases for us in (62.5,31.25,15.625)]
    run_batch(jobs,'sensitivity_270101_1325.csv.gz',partial(pair,models=panel,offset=155000000,include_ref=True),4)
    replay=metrics.load('sensitivity',18)
    b={(x['arm'],x['seed']):x for x in raw}
    for q in replay:
        v=b[q['arm'],q['seed']]
        assert v['pose']==q['pose']
        if q['us']=='62.5':assert q==v
    audit=[report(r)for r in raw+ [x for x in replay if x['us']!='62.5']]
    metrics.write('identity_270101_1325.csv',audit)
    for a,g in metrics.group(audit,'arm').items():
        u=[r for r in g if r['us']=='62.5']
        print(a,len(u),sum(t['mechanical']for t in u),sum(t['focal_pass']for t in u),sum(t['wrong_single']for t in u))
        for r in g:
            if (r['case'],r['rep']) in cases:print(a,*[r[k]for k in ['case','us','crossings','exit_order','gap_ms']])


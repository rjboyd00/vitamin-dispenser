"""Check matched states and retain bottle-level outcomes alongside attempt counts."""
from metrics_261229_1828 import Dataset,ROOT,np,csv,json,single,clean,seated,flag
from datetime import datetime
from collections import Counter
from statistics import mean
import sys

def get(key):
    return Dataset(sorted((ROOT/'results').glob(key+'_*'))[0])

def rows(d,v):
    return [r for seq in d.by[v].values() for r in seq]

def summary(d,v):
    rs=rows(d,v)
    out=d.summary(v)
    for k in ['clean','singles','empty','stopped','multi','pinch','seated']:
        out['first_'+k]=d.summary(v,'first')[k]
    for k in ['blade_block','unfilled']:
        out[k]=sum(r['status']==k for r in rs)
    for k,x in [('blade_opp50mN_ms',10),('blade_cap_ms',.001),('blade_contact_ms',1),('retried',1)]:
        out['attempts_with_'+k]=sum(float(r.get(k,0))>=x for r in rs)
    for k in ['blade_contact_N','blade_return_mm','blade_overlap_mm','rotor_overlap_mm','dwell_overlap_mm']:
        out['max_'+k]=max(float(r.get(k,0)) for r in rs) if k in rs[0] else ''
    out['avg_stroke_mm']=round(mean(float(r['stroke_mm']) for r in rs),4) if 'blade' in d.variants[v] and d.variants[v]['blade'] else ''
    out['clean_after_retry']=sum(float(r.get('retried',0))==1 and clean(r) for r in rs)
    out['no_exit_while_ready']=sum(seated(r) and not single(r) for r in rs)
    out['single_without_ready']=sum(single(r) and not seated(r) for r in rs)
    out['samples_at_limit']=sum(int(float(r.get('full_iter_samples',0))) for r in rs)
    out['contact_samples']=sum(int(float(r.get('contact_samples',0))) for r in rs)
    assert len(rs)==out['singles']+out['empty']+out['stopped']+out['multi']
    for r in rs:
        assert len(set(r['exits'].split()))==int(r['drops'])
        assert int(r['seat_exited'])==(r['id'] in r['exits'].split())
    return out

def sensitivity(d,ref):
    rows=[]
    for name in d.by:
        tag,v=name.split('__')
        s=summary(d,name)
        s.update(condition=tag,device=v)
        change=0
        for seed,seq in d.by[name].items():
            a,b=seq[0],ref.by[v][seed][0]
            if tag=='nominal':assert dict(a,variant=v)==b,(seed,name,[(k,a[k],b[k]) for k in a if a[k]!=b[k] and k!='variant'])
            if (a['status'],a['drops'])!=(b['status'],b['drops']):change+=1
        s['different_first_outcome']=change
        rows.append(s)
    return rows

def paired(d,ref,alt):
    return next(r for r in d.paired(ref,alt) if r['metric']=='perfect_fills')

def audit(doc):
    counts={}
    for k,t in doc.items():
        vals={}
        for v,run in t.by.items():
            c=t.variants[v]
            for seed,seq in run.items():
                signature=tuple(seq[0][key] for key in ['start_count','initial_id','initial_z','initial_angle','initial_y','initial_ready'])
                key=(seed,c['width'],c['name'].split('__')[0] if k=='sensitivity' else c['step'] if k in ('refine','solver') else '')
                assert vals.setdefault(key,signature)==signature,(k,seed,v)
        counts[k]=dict(groups=len(vals),first_turns=len(t.seeds)*len(t.by))
    for v,runs in doc['retry'].by.items():
        for seed,seq in runs.items():
            a,b=seq[0],doc['comparison'].by['plain'][seed][0]
            assert int(float(a['first_ready']))==int(b['ready'])
            if not float(a['retried']):
                assert all(a[k]==b[k] for k in ('status','drops','end','pinch50_ms','exits'))
    for v,runs in doc['occupancy'].by.items():
        for seed,seq in runs.items():
            assert float(seq[0]['first_ready'])==int(doc['confirm'].by['plain'][seed][0]['ready'])
    for v,runs in doc['refine'].by.items():
        tag,name=v.split('__')
        for seed,seq in runs.items():
            a=seq[0]
            if tag in ('base','half'):
                b=doc['sensitivity'].by[('nominal' if tag=='base' else 'dt025')+'__'+name][seed][0]
                assert all(a[k]==b[k] for k in b if k!='variant')
            if tag.startswith('hold'):assert a['state']==doc['refine'].by['base__plain'][seed][0]['state']
    return counts

def write_csv(path,records):
    with path.open('x',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(records[0]))
        wr.writeheader();wr.writerows(records)
    assert len(list(csv.DictReader(path.open())))==len(records)

def main():
    doc={k:get(k) for k in ['screen','holdout','pilot','comparison','confirm','sensitivity','retry','occupancy','refine','solver']}
    checks=audit(doc)
    summaries=[summary(t,v) for t in doc.values() for v in t.by]
    differences=[r for k,refs in [('holdout',['full_fixed','mid_fixed','mid_zero','short_fixed']),
                   ('comparison',['plain','nudge','plain_slide','sweep']),('confirm',['plain','nudge','plain_slide']),('retry',['pulse']),('occupancy',['pulse_two','pulse_three','pulse_nudge_two'])]
                 for a in refs for b in doc[k].by if b!=a and (k!='holdout' or b.split('_')[0]==a.split('_')[0])
                 for r in doc[k].paired(a,b)]
    settings=sensitivity(doc['sensitivity'],doc['comparison'])
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/f'tables_{stamp}';folder.mkdir()
    write_csv(folder/f'counts_{stamp}.csv',summaries)
    write_csv(folder/f'paired_{stamp}.csv',differences)
    write_csv(folder/f'sensitivity_{stamp}.csv',settings)
    (folder/f'checks_{stamp}.json').write_text(json.dumps(checks,indent=2))
    print(folder,len(summaries),'settings',len(differences),'paired measures')
if __name__=='__main__':main()

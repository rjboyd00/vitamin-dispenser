"""Read-only ledgers. Paired bootstrap treats all starts of a pill model as one block."""
from pathlib import Path
import csv,gzip,numpy as np
from collections import defaultdict,Counter
dir=Path(__file__).resolve().parent
def read(key,count,other=dir):
    path,=other.glob(key+'_*.csv.gz')
    with gzip.open(path,'rt')as f:data=list(csv.DictReader(f))
    assert len(data)==count,(key,len(data))
    return data
def divide(rows,f):
    out=defaultdict(list)
    for r in rows:out[f(r)].append(r)
    return out
def write(name,items):
    with (dir/(name+'_270101_1455.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
def label(t):
    return 'gel'if t['shape']=='softgel'else 'capsule'if t['shape']=='capsule'else 'tablet_shape'
def met(r):
    f=lambda k:float(r[k])
    y=lambda k:int(r[k]=='True')
    item={k:y(k)for k in 'counted_one safe_check overlap_flag pinch_flag stall unsafe_command unresolved early trip'.split()}
    item['double']=int(int(r['lower'])>=2)
    item['brief_opposing']=int(f('opp_peak_N')>=.5 and f('opp_longest_ms')<10.)
    item['pair_hopper_peak']=int(r['opp_zone_a']==r['opp_zone_b']=='hopper' and f('opp_peak_N')>=.5)
    item['hopper_warning']=int(y('pinch_flag')and r['pinch_zone']=='hopper')
    item['peak_fill']=int(f('any_time_s')<.20)
    return item
zones='pair fixed hopper stair lip back jaw floor wall drum any'.split()
def summary(batch,name,g,sub):
    d=dict(batch=batch,arm=name,subset=sub,models=len(set(x['case']for x in g)),n=len(g))
    d.update({k:sum(x[k]for x in [met(t) for t in g])for k in met(g[0])})
    for k in ['any_peak_N','any_sum_N','opp_peak_N','opp_longest_ms','any_slip_mJ','stair_slip_mJ','any_compression_mJ','hopper_peak_N','stair_peak_N']:
        d.update({k+'_'+s:val for s,val in zip(('p50','p95','max'),np.percentile([float(t[k])for t in g],[50,95,100]))})
    return d
def paired(batch,a,b,before,after):
    by_seed={t['seed']:t for t in after}
    assert len(before)==len(after)==len(by_seed)==len(set(t['seed']for t in before))
    blocks=defaultdict(list)
    ks=list(met(before[0]))
    for r in before:
        t=by_seed[r['seed']]
        assert all(t[k]==r[k]for k in 'case us pose load rep stress dx dz delay left_bias right_bias insert dy uz cal_l cal_r'.split())
        x=met(r);y=met(t)
        blocks[(r['case'],r['insert'])].append([y[k]-x[k]for k in ks]+[float(t[k])-float(r[k])for k in ('any_peak_N','any_slip_mJ')])
    m=len(blocks)
    mat=np.asarray(list(blocks.values()))
    assert mat.ndim==3
    rng=np.random.default_rng(80432)
    groups=divide(list(enumerate(blocks)),lambda e:e[1][1])
    draws=np.concatenate([rng.choice([j for j,_ in e],size=(10000,len(e)))for e in groups.values()],axis=1)
    means=mat[:,:,:-2].mean(axis=1)
    delta=means.mean(axis=0)*100
    boot=means[draws].mean(axis=1)*100
    low,high=np.percentile(boot,[2.5,97.5],axis=0)
    row=dict(batch=batch,baseline=a,comparison=b,n=len(before),models=m)
    for j,k in enumerate(ks):
        yield dict(**row,measure=k,unit='percentage_points',estimate=delta[j],lo=low[j],hi=high[j])
    for j,k in [(-2,'any_peak_N'),(-1,'any_slip_mJ')]:
        med=np.median(mat[:,:,j])
        sample=np.concatenate([np.median(mat[:,:,j][u],axis=(1,2))for u in np.array_split(draws,20)])
        lo,hi=np.percentile(sample,[2.5,97.5])
        yield dict(**row,measure=k,unit='median_paired_difference',estimate=med,lo=lo,hi=hi)
def main():
    tables=[];pairs=[];zone_rows=[]
    for batch,n in [('pilot',2160),('wait',1296),('fine',432),('caplets',1242),('capfine',414)]:
        rows=read(batch,n)
        key='opening'if batch.startswith('cap')else 'face'
        arms=divide(rows,lambda r:r[key])
        first='12.0'if key=='opening'else 'base'
        print(batch,Counter(r['pinch_zone']for r in rows if r['pinch_flag']=='True'))
        if batch=='wait':
            assert len(set(t['case']for t in rows if t['new_model']=='True'))==32
        for name,g in arms.items():
            subtables={'all':g,**divide(g,label),**divide(g,lambda r:'shape_'+r['shape']),**divide(g,lambda r:r['load'])}
            if batch=='wait':subtables.update(unseen=[r for r in g if r['new_model']=='True'],rep0=[r for r in g if r['rep']=='0'])
            if key=='opening':subtables.update(case3347=[r for r in g if r['case']=='3347'])
            for sub,part in subtables.items():tables.append(summary(batch,name,part,sub))
            if first!=name:pairs.extend(paired(batch,first,name,arms[first],g))
            if name=='grippy':pairs.extend(paired(batch,'targeted',name,arms['targeted'],g))
            if name=='mild' and batch=='wait':
                pairs.extend(paired('unseen',first,name,[r for r in arms[first] if r['new_model']=='True'],subtables['unseen']))
    data=read('resized',612)
    for stage,sel in [('resized',data),('pilot',[t for t in read('pilot',2160)if t['face']=='base'])]:
        for k in zones:
            col=lambda field:np.array([float(r[k+'_'+field])for r in sel])
            valid=col('peak_N')>0
            zone_rows.append(dict(panel=stage,zone=k,n=len(sel),hit=sum(valid),
                top_hardware=sum(max(zones[1:-1],key=lambda z:float(r[z+'_peak_N']))==k for r in sel),
                peak_p50=np.median(col('peak_N')),peak_p95=np.percentile(col('peak_N'),95),
                approach_p50_mm_s=np.median(col('closing_mm_s')[valid])if valid.any()else '',
                approach_p95_mm_s=np.percentile(col('closing_mm_s')[valid],95)if valid.any()else '',
                slip_mJ=sum(col('slip_mJ')),compression_mJ=sum(col('compression_mJ'))))
    old=dir.parent/'roll_feed_270101_1328'
    archive={(r['seed'],r['arm']):r for batch,n in [('three',0),('width',864),('transfer',1296),('repeat',864)] if n for r in read(batch,n,old)}
    checks=0
    for r in data:
        prev=archive[r['seed'],'park' if r['arm']=='park'else 'three']
        if r['arm']=='park'or abs(float(prev['flat_width'])-float(r['toe'])*2)<1e-6:
            assert all(r[k]==prev[k]for k in (r.keys()&prev.keys())-{'arm'})
            checks+=1
    assert checks==495
    e={r['seed']for r in read('transfer',1296,old)}
    for k,sel in [('all',data),('C+D',[r for r in data if r['seed']not in e]),('E',[r for r in data if r['seed']in e])]:tables.append(summary('resized','adjusted',sel,k))
    groups=divide(read('fish',432),lambda r:(r['us'],r['opening'],r['face']))
    timings=[]
    for (step,w,f),g in sorted(groups.items()):
        assert len(g)==36 and all(int(t['status'])==0 and float(t['initial_overlap'])==0 for t in g)
        v=lambda key:np.array([float(r[key])for r in g])
        timings.append(dict(us=step,opening=w,face=f,n=len(g),approaches=sum(r['reached']=='True'for r in g),
            pinch=sum(v('opp_longest_ms')>=10.),overlap=sum(v('max_depth')>.25),peak_N=np.median(v('any_peak_N')),
            p95_N=np.percentile(v('any_peak_N'),95),max_N=max(v('any_peak_N')),slip_mJ=np.median(v('any_slip_mJ'))))
    control=read('recheck',234);flex=read('extreme',468)
    rmap={(t['seed'],t['us']):t for t in data}
    same=[t for t in control if t['face']=='base'and(t['seed'],t['us'])in rmap]
    assert len(same)==39 and all(t==rmap[t['seed'],t['us']]for t in same)
    groups=divide(control+flex,lambda r:(r['us'],r['face'],r.get('K_N_mm','original')))
    for (us,face,k),g in sorted(groups.items()):
        assert len(g)==39
        tables.append(summary('stress_'+us,face+'_'+k,g,'all'))
    flook={(t['seed'],t['us'],t['face']):t for t in flex if t['K_N_mm']=='0.0'}
    repeat=[]
    for r in control:
        t=flook[r['seed'],r['us'],r['face']]
        assert t['pose']==r['pose']
        repeat.append({k:r[k]for k in ('case','seed','us','face','load','rep')}|dict(
            original_N=r['any_peak_N'],reordered_N=t['any_peak_N'],same_prefix=t['prefix']==r['prefix'],
            changed_single=r['counted_one']!=t['counted_one'],changed_pass=r['safe_check']!=t['safe_check'],
            changed_pinch=r['pinch_flag']!=t['pinch_flag']))
    write('order',repeat);write('summary',tables);write('paired',pairs);write('zone',zone_rows);write('approach',timings)
if __name__=='__main__':main()

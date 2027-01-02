"""Audit common launches, prior first commands, and stage counts without mixing endpoint definitions."""
from pathlib import Path
import csv,json,hashlib,gzip
from collections import Counter,defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parent
def read(stem):
    with next(ROOT.glob(stem+'_*.csv')).open()as f:return list(csv.DictReader(f))
def key(r):return r['case'],r['load'],r['rep']
def numeric(v):return float({'True':1,'False':0}.get(v,v))
def hashpose(x):return hashlib.sha256(x.tobytes()).hexdigest()[:16]
def verify(rows):
    dry=read('preflight')
    pilot=read('pilot')+read('shapes')
    assert len(dry)==len(rows)==267 and len(pilot)==21
    ref={key(r):r for r in dry}
    actual={key(r):r for r in rows}
    assert len(ref)==len(actual)==267 and ref.keys()==actual.keys()
    assert len(set(r['case']for r in rows))==89
    assert Counter(r['load']for r in rows)==dict(solo=89,last2=89,pile=89)
    assert len(set(r['pose']for r in rows))==len(rows)
    grouped=defaultdict(list)
    for r in rows:grouped[r['case']].append(r)
    for g in grouped.values():
        one,two,five=sorted([json.loads(r['launch'])for r in g],key=len)
        assert one==five[:1] and two==five[:2]
        assert len({r['floor_sensor']for r in g})==1 and len({r['drum_sensor']for r in g})==3
        assert len({r['floor_L']for r in g})==3 and len({r['drum_L']for r in g})==1
    for r in rows+pilot:
        x=np.asarray(json.loads(r['launch']),np.float64)
        assert x.shape==({'solo':1,'last2':2,'pile':5}[r['load']],7)
        assert hashpose(x)==r['pose'] and r['native_drum_pose']!=r['pose']
        assert float(r['max_launch_delta'])<1e-12
        assert min(float(r[k])for k in ('drum_gap_mm','floor_gap_mm'))>0
        if r['load']!='solo':assert float(r['pair_gap_mm'])>0
    for k,r in actual.items():
        assert all(r[col]==v for col,v in ref[k].items()),k
        assert r['floor_cmd']=='1'
    matched=0
    for r in pilot:
        if r['rep']!='611':continue
        a=actual[key(r)]
        for u in ('pose','floor_sensor','drum_sensor','drum_turn','drum_seen','floor_code'):
            assert r[u]==a[u],(key(r),u)
        for u,v in [('floor_trigger','floor_trigger_s'),('floor_exits','floor_exits_n'),('floor_release','floor_released'),
                    ('floor_max_mm','floor_max_mm'),('floor_blade_N','floor_blade_N'),('drum_max_mm','drum_max_overlap_mm'),
                    ('drum_exits','drum_lower'),('drum_jaw_N','drum_jaw_peak_N')]:
            assert abs(numeric(r[u])-numeric(a[v]))<=1e-6,(key(r),u,r[u],a[v])
        matched+=1
    assert matched==15
    with gzip.open(ROOT.parent/'recovery_270101_1201/repeat_270101_1206.csv.gz','rt')as f:
        arch=[r for r in csv.DictReader(f)if r['case']=='12541'and r['variant']=='long'and r['cmd']=='1']
    assert len(arch)==6
    lookup={key(r):r for r in pilot}
    for old in arch:
        r=lookup[key(old)]
        assert r['pose'][:12]==old['pose'] and r['floor_sensor']==old['sensor_config']
        assert r['floor_exits']==old['exits_n'] and r['floor_trigger']==old['trigger_s']
        if r['rep']=='611':assert actual[key(r)]['floor_obs_13_trajectory']==old['obs_13_trajectory']
    return dict(dry=len(ref),pairs=len(actual),native_first_rechecks=matched,archived_commands=len(arch),
        archived_time_series=2,max_launch_delta=max(float(r['max_launch_delta'])for r in rows),
        floor_fault_inputs=len(set(r['floor_sensor']for r in rows)),
        drum_fault_inputs=len(set(r['drum_sensor']for r in rows)))
def describe(r):
    b=lambda k:numeric(r[k])
    n=int(r['floor_exits_n']);m=int(r['drum_lower'])
    fd=b('floor_trigger_s')>=0;fr=b('floor_released')>0
    ds=b('drum_seen')>=0;dt=b('drum_turn')>=0
    return dict(floor_solver=b('floor_code')!=0,floor_trigger=fd,floor_open=fr,
        floor_guide=b('floor_guide_stall'),floor_no_trigger=not fd,floor_trigger_no_open=fd and not fr,
        floor_one=n==1,floor_none=n==0,floor_multiple=n>1,floor_open_no_exit=fr and not n,
        floor_no_open_exit=not fr and n>0,floor_confirmed=b('floor_confirmed'),
        floor_missed=b('floor_missed'),floor_spurious=b('floor_spurious'),floor_foreign=b('floor_foreign')>0,
        floor_uncommanded=b('floor_uncommanded')>0,floor_numerical=b('floor_numerical'),
        floor_blade_warning=b('floor_blade_N')>=.50,floor_opposed_warning=b('floor_opposed_s')>=.010,
        floor_overlap=b('floor_max_mm')>.25,floor_overload=b('floor_overload'),
        drum_solver=b('drum_solver_code')!=0,drum_neck=b('drum_neck_pass'),drum_approach=b('drum_approach'),
        drum_seen=ds,drum_no_signal=not ds,drum_seen_no_turn=ds and not dt,drum_turn=dt,
        drum_turn_no_exit=dt and not m,drum_no_turn_exit=not dt and m>0,drum_one=m==1,drum_multiple=m>1,
        drum_none=m==0,drum_counted_one=b('drum_counted_one'),drum_extra=b('drum_extra')>0,
        drum_unresolved=b('drum_unresolved'),drum_overlap=b('drum_overlap_flag'),drum_pinch=b('drum_pinch_flag'),
        drum_stall=b('drum_stall'),drum_unsafe=b('drum_unsafe_command'))
def counts(rows):
    result=[]
    blocks=[('all',rows)]
    for col in ('load','shape'):
        for name in sorted(set(r[col]for r in rows)):blocks.append((name,[r for r in rows if r[col]==name]))
    for name,g in blocks:
        vals=[describe(r)for r in g]
        result.append(dict(subset=name,n=len(g),**{k:int(sum(t[k]for t in vals))for k in vals[0]}))
    return result
def intervals(rows):
    # Resample whole models including all load conditions. No cross-controller pass-rate contrasts.
    groups=defaultdict(list)
    for r in rows:groups[r['case']].append(describe(r))
    assert all(len(x)==3 for x in groups.values())
    keys='floor_trigger floor_open floor_one floor_numerical drum_seen drum_turn drum_one drum_overlap'.split()
    m=np.array([[sum(r[k]for r in g)/3 for k in keys]for g in groups.values()])
    rng=np.random.default_rng(2701011607)
    boot=rng.multinomial(len(m),np.full(len(m),1/len(m)),size=20000)@m/len(m)
    low,high=np.percentile(boot,[2.5,97.5],axis=0)
    return [dict(metric=k,mean=m[:,j].mean(),lower95=low[j],upper95=high[j])for j,k in enumerate(keys)]
def write(stem,rows):
    with (ROOT/(stem+'_270101_1607.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':
    rows=read('paired')
    status=verify(rows)
    print(status)
    result=counts(rows)
    print(result[0])
    write('stages',result)
    write('intervals',intervals(rows))
    with (ROOT/'audit_270101_1607.json').open('x')as f:json.dump(status,f,indent=2)


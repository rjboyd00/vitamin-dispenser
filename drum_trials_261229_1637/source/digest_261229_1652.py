"""Check every input row and summarize matched bottle experiments, without pooling screens."""
from pathlib import Path
from collections import defaultdict
from datetime import datetime
import csv, json, statistics
BASE=Path(__file__).resolve().parents[1]
def complete(r):
    return r['status']=='complete'
def drops(r):
    return int(r['drops'])
def good(r):
    return complete(r) and drops(r)==1
def pinch(r,n=50):
    return float(r['pinch'+str(n)+'_ms'])>=10
def clean(r):
    return good(r) and not pinch(r)

def read(folder):
    with next(folder.glob('config_*.json')).open() as f:c=json.load(f)
    with next(folder.glob('cycles_*.csv')).open() as f:rows=list(csv.DictReader(f))
    groups=defaultdict(lambda:defaultdict(list))
    for r in rows:groups[r['variant']][int(r['seed'])].append(r)
    assert {v['name'] for v in c['configs']}==set(groups),folder
    for name,g in groups.items():
        assert sorted(g)==c['seeds']
        for seed,rs in g.items():
            stock=int(rs[0]['start_count'])
            for seq,r in enumerate(rs):
                assert int(r['cycle'])==seq+1 and int(r['stock'])==stock and stock>0,(folder,r)
                assert r['status'] in ('stall','complete','timeout')
                assert seq==0 or complete(rs[seq-1])
                assert 0<=float(r['pinch100_ms'])<=float(r['pinch50_ms'])<=float(r['pinch25_ms'])
                stock-=drops(r)
            assert len(rs)==c['cycles'] or not complete(rs[-1]) or stock==0
    return c,groups

def table(folder):
    config,groups=read(folder)
    for name,g in groups.items():
        runs=list(g.values())
        n=config['cycles']
        first=[rs[0] for rs in runs]
        allrows=[r for rs in runs for r in rs]
        for scope,rows in [('first',first),('all',allrows)]:
            def count(fun):return sum(bool(fun(r)) for r in rows)
            def starts(fun):return sum(any(fun(r) for r in rs) for rs in runs)
            a=dict(experiment=folder.name,variant=name,scope=scope,fills=len(runs),planned_per_fill=n,
                attempts=len(rows),one_completed=count(good),one_no_flag=count(clean),
                empty_completed=count(lambda r:complete(r) and drops(r)==0),multi_completed=count(lambda r:complete(r) and drops(r)>1),
                stall=count(lambda r:r['status']=='stall'),timeout=count(lambda r:r['status']=='timeout'),
                interrupted_after_exit=count(lambda r:not complete(r) and drops(r)>0),
                total_exits=sum(drops(r) for r in rows),multi_any=count(lambda r:drops(r)>1),
                flag_025=count(lambda r:pinch(r,25)),flag_050=count(pinch),flag_100=count(lambda r:pinch(r,100)),
                intrusion_over_half_mm=count(lambda r:float(r['max_intrusion_mm'])>.5),
                largest_intrusion_mm=max(float(r['max_intrusion_mm']) for r in rows),
                low_aligned=count(lambda r:r['variant'] not in ('short','shortcup','coin','oval') and float(r.get('seat_z',r['low_z']))<=19 and float(r.get('seat_deg',r['low_axis_deg']))<=6),
                min_fill=min(int(r['start_count']) for r in rows),max_fill=max(int(r['start_count']) for r in rows))
            assert sum(a[k] for k in ['one_completed','empty_completed','multi_completed','stall','timeout'])==len(rows)
            if name in ('short','shortcup','coin','oval'):a['low_aligned']=''
            a.update(fills_with_stop=starts(lambda r:not complete(r)),fills_with_two_empty_in_row=starts(lambda r:int(r['empty_streak'])>=2),
                     fills_with_flag=starts(pinch),fills_all_one=sum(sum(map(good,rs))==n for rs in runs),
                     fills_all_one_no_flag=sum(sum(map(clean,rs))==n for rs in runs))
            yield a
def results():
    tables={}
    for x in ['paired','timing','tolerance','holdout','variety','sensitivity','motion','refined','geometry','pulse']:
        folder=next((BASE/'results').glob(x+'_*'))
        tables[x]={(r['variant'],r['scope']):r for r in table(folder)}
    return tables

if __name__=='__main__':
    tables=results()
    dest=BASE/datetime.now().strftime('trial_summary_%y%m%d_%H%M.csv')
    rows=[r for table in tables.values() for r in table.values()]
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(dest)
    for exp in ['paired','timing']:
        for (key,scope),r in tables[exp].items():
            if scope=='all' and exp in ('variety','sensitivity'):continue
            keys=['attempts','one_completed','one_no_flag','empty_completed','stall','timeout','multi_any','flag_025','flag_050','flag_100','fills_with_two_empty_in_row','fills_all_one','fills_all_one_no_flag','low_aligned','min_fill','max_fill']
            print(key,scope,*[r[k] for k in keys])

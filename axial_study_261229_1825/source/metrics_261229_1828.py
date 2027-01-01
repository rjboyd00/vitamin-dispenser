"""Aggregate at the bottle level. Refuse duplicate or inconsistent rows."""
from collections import defaultdict, Counter
from pathlib import Path
import csv, json, math, statistics, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def flag(r,code='50'):
    return int(r[f'pinch{code}_ms'])>=10
def single(r):
    return r['status']=='complete' and int(r['drops'])==1
def clean(r):
    return single(r) and not flag(r)
def seated(r):
    return int(r['ready'])==1
def aligned(r):
    return int(r['aligned'])==1

class Dataset:
    def __init__(self,folder):
        self.folder=Path(folder)
        self.settings=json.loads(next(self.folder.glob('config*.json')).read_text())
        self.seeds=self.settings['seeds']
        self.variants={x['name']:x for x in self.settings['configs']}
        self.n=self.settings['cycles']
        self.by=defaultdict(lambda:defaultdict(list))
        with next(self.folder.glob('cycles*.csv')).open() as f:
            for r in csv.DictReader(f):self.by[r['variant']][int(r['seed'])].append(r)
        assert set(self.variants)==set(self.by)
        starts={}
        for v,runs in self.by.items():
            assert sorted(runs)==sorted(self.seeds)
            for seed,rows in runs.items():
                c=self.variants[v]
                count=int(rows[0]['stock'])
                assert count==starts.setdefault(seed,count)
                for t,r in enumerate(rows):
                    assert t+1==int(r['cycle']) and int(r['stock'])==count
                    assert int(r['pinch25_ms'])>=int(r['pinch50_ms'])>=int(r['pinch100_ms'])
                    assert not t or rows[t-1]['status']=='complete'
                    count-=int(r['drops'])
                assert len(rows)==self.n or rows[-1]['status']!='complete' or not count

    def summary(self,v,scope='all'):
        runs=list(self.by[v].values())
        rs=[r for seq in runs for r in (seq[:1] if scope=='first' else seq)]
        count=lambda fn:sum(bool(fn(r)) for r in rs)
        maxval=lambda k:max(float(r[k]) for r in rs)
        minval=lambda k:min(float(r[k]) for r in rs)
        cfg=self.variants[v]
        return dict(study=self.folder.name,name=v,scope=scope,width=cfg['width'],peak=cfg['amplitude'],hz=cfg['hz'],
          starts=len(runs),attempts=len(rs),singles=count(single),clean=count(clean),empty=count(lambda r:r['status']=='complete' and int(r['drops'])==0),
          stopped=count(lambda r:r['status']!='complete'),stall=count(lambda r:r['status']=='stall'),timeout=count(lambda r:r['status']=='timeout'),
          lockouts=count(lambda r:r['status'] in ('off_center','interference')),stop_after_exit=count(lambda r:r['status']!='complete' and int(r['drops'])>0),
          multi=count(lambda r:int(r['drops'])>=2),pinch=count(flag),low_force=count(lambda r:flag(r,'25')),high_force=count(lambda r:flag(r,'100')),
          pinch_load=count(lambda r:int(r['load50_ms'])>=10),seated=count(seated),aligned=count(aligned),
          same_exit=count(lambda r:seated(r) and int(r['seat_exited']) and single(r)),high=count(lambda r:int(r['high'])),
          mean_abs_centered_y=round(stat([abs(float(r['y'])) for r in rs if seated(r)]),4),
          perfect_fills=sum(len(seq)==self.n and all(map(clean,seq)) for seq in runs),
          single_fills=sum(len(seq)==self.n and all(map(single,seq)) for seq in runs),
          two_empty=sum(any(int(r['empty_streak'])>=2 for r in seq) for seq in runs),
          min_shoulder=minval('shoulder_mm'),min_rear=minval('rear_mm'),
          y_min=minval('slide_min_mm'),y_max=maxval('slide_max_mm'),max_error=maxval('max_path_error'),max_recenter=maxval('recenter_mm'),
          max_force=maxval('axis_force_N'),max_contact=maxval('contact_y_N'),max_overlap=maxval('max_intrusion_mm'),
          clipped=count(lambda r:float(r['saturated_ms'])>0))
    def paired(self,a,b):
        """B minus A. Bootstrap independent bottle starts, preserving matched fills."""
        funcs=dict(first_ready=lambda rs:seated(rs[0]),first_single=lambda rs:single(rs[0]),
            first_clean=lambda rs:clean(rs[0]),first_stop=lambda rs:rs[0]['status']!='complete',
            first_pinch=lambda rs:flag(rs[0]),clean_per_start=lambda rs:sum(map(clean,rs)),
            singles_per_start=lambda rs:sum(map(single,rs)),seated_per_start=lambda rs:sum(map(seated,rs)),
            perfect_fills=lambda rs:len(rs)==self.n and all(map(clean,rs)),
            stopped_fills=lambda rs:rs[-1]['status']!='complete',
            flagged_fills=lambda rs:any(map(flag,rs)))
        rng=np.random.default_rng(9901)
        indices=rng.integers(0,len(self.seeds),size=(20000,len(self.seeds)))
        for key,fn in funcs.items():
            x,y=[np.array([int(fn(self.by[v][seed])) for seed in self.seeds]) for v in (a,b)]
            diff=y-x
            interval=np.quantile(diff[indices].mean(axis=1),[.025,.975])
            yield dict(study=self.folder.name,a=a,b=b,metric=key,n=len(diff),sum_a=x.sum(),sum_b=y.sum(),
                       mean_delta=round(float(diff.mean()),5),lo=round(float(interval[0]),5),hi=round(float(interval[1]),5),
                       improved_value=int((diff>0).sum()),same_value=int((diff==0).sum()),lower_value=int((diff<0).sum()))

def stat(x):return statistics.mean(x) if x else math.nan
def show(folder):
    t=Dataset(folder)
    fields='name attempts clean singles empty stopped lockouts pinch pinch_load seated aligned same_exit high perfect_fills mean_abs_centered_y min_shoulder max_error clipped'.split()
    print(folder,*fields)
    for v in t.by:
        s=t.summary(v)
        print(*[s[k] for k in fields])
if __name__=='__main__':
    for x in sys.argv[1:]:show(Path(x))

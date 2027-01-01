"""Recompute summaries, preserving the matched fill as the comparison unit."""
from collections import defaultdict,Counter
from pathlib import Path
from datetime import datetime
from statistics import mean,median
import csv,json,numpy as np
ROOT=Path(__file__).resolve().parents[1]
def clean(r):
    return r['status']=='complete' and int(r['drops'])==1 and int(r['pinch_ms'])<10
def code(r):
    return r['status'],int(r['drops'])
def flag(r):return int(r['pinch_ms'])>=10

class Study:
    def __init__(self,tag):
        self.tag=tag
        p=sorted((ROOT/'results').glob(tag+'_*'))[0]
        self.path=p
        self.cfg=json.loads(next(p.glob('config*')).read_text())
        self.cycles=self.cfg['turns']
        self.seeds=self.cfg['seeds']
        self.configs={(c['pill'],c['name']):c for g in self.cfg['configs'] for c in g}
        self.groups=defaultdict(lambda:defaultdict(list))
        self.all=list(csv.DictReader(next(p.glob('cycles*')).open()))
        for r in self.all:
            self.groups[r['pill'],r['design']][int(r['seed'])].append(r)
        assert set(self.groups)==set(self.configs)
        initial={}
        for (p,v),runs in self.groups.items():
            assert sorted(runs)==self.seeds
            for seed,rs in runs.items():
                assert len(rs)==self.cycles or rs[-1]['status']!='complete'
                first=rs[0]; signature=(first['start_signature'],first['pieces'])
                assert initial.setdefault((p,seed),signature)==signature
                stock=int(first['pieces'])
                out=set()
                for i,r in enumerate(rs):
                    assert int(r['turn'])==i+1 and int(r['stock'])==stock
                    assert not i or rs[i-1]['status']=='complete'
                    assert int(r['light_ms'])>=int(r['pinch_ms'])>=int(r['heavy_ms'])
                    ids=set(map(int,r['exits'].split()))
                    assert len(ids)==int(r['drops']) and not ids&out
                    assert all(0<=x<int(first['pieces']) for x in ids)
                    out.update(ids)
                    stock-=len(ids)
                    assert not r.get('warnings',''),(tag,r)
        self.signatures=initial
    def rows(self,p,v,first=False):
        return [r for rs in self.groups[p,v].values() for r in (rs[:1] if first else rs)]
    def stats(self,p,v,first=False):
        runs=self.groups[p,v]
        rs=self.rows(p,v,first)
        c=self.configs[p,v]
        count=lambda f:sum(bool(f(r)) for r in rs)
        return dict(study=self.tag,pill=p,design=v,scope='first' if first else 'all',seeds=len(runs),
            turns=len(rs),clean=count(clean),single=count(lambda r:code(r)==('complete',1)),
            empty=count(lambda r:code(r)==('complete',0)),multi=count(lambda r:int(r['drops'])>1),
            stall=count(lambda r:r['status']=='stall'),timeout=count(lambda r:r['status']=='timeout'),
            stopped_after_exit=count(lambda r:r['status']!='complete' and int(r['drops'])>0),
            pinch=count(flag),light=count(lambda r:int(r['light_ms'])>=10),heavy=count(lambda r:int(r['heavy_ms'])>=10),
            complete_clean_fills=sum(len(seq)==self.cycles and all(map(clean,seq)) for seq in runs.values()),
            full_sequence_length=self.cycles,active_slot_mm=c['span'],straight_width_mm=round(c['r']*2,3),depth_mm=round(22-c['seat'],3),
            guide_gap_mm=c['lane'],max_overlap_mm=max(float(r['max_overlap_mm']) for r in rs),
            min_load=min(int(r['pieces']) for r in rs),max_load=max(int(r['pieces']) for r in rs))
    def compare(self,p,a,b):
        left=self.groups[p,a]; right=self.groups[p,b]
        assert set(left)==set(right)
        out=[]
        for metric,f in [('clean_first',lambda rs:clean(rs[0])),('two_clean',lambda rs:len(rs)==2 and all(map(clean,rs))),
                         ('any_stop',lambda rs:rs[-1]['status']!='complete'),('any_pinch',lambda rs:any(map(flag,rs))),
                         ('any_multi',lambda rs:any(int(r['drops'])>1 for r in rs))]:
            if metric=='two_clean' and self.cycles!=2:continue
            x,y=[np.array([int(f(t[s])) for s in self.seeds]) for t in [left,right]]
            delta=y-x
            boot=np.random.default_rng(231).choice(delta,size=(20000,len(delta))).mean(axis=1)
            lo,hi=np.quantile(boot,[.025,.975])
            out.append(dict(study=self.tag,pill=p,a=a,b=b,measure=metric,n=len(x),sum_a=x.sum(),sum_b=y.sum(),
                a_only=(delta<0).sum(),b_only=(delta>0).sum(),both=((x+y)==2).sum(),neither=((x+y)==0).sum(),
                difference=delta.mean(),low=lo,high=hi))
        return out

def step_checks(old,new):
    assert all(old.signatures[key]==v for key,v in new.signatures.items())
    result=[]
    for p,v in new.groups:
        t=[(old.groups[p,v][s][0],new.groups[p,v][s][0]) for s in new.seeds]
        result.append(dict(study=new.tag,pill=p,design=v,n=len(t),coarse_clean=sum(clean(a) for a,b in t),
            fine_clean=sum(clean(b) for a,b in t),changed_outcome=sum(code(a)!=code(b) for a,b in t),
            changed_clean=sum(clean(a)!=clean(b) for a,b in t),changed_warning=sum(flag(a)!=flag(b) for a,b in t),
            fine_multi=sum(int(b['drops'])>=2 for a,b in t)))
    return result

def write(path,rs):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def main():
    doc={k:Study(k) for k in ['rescreen','validation','edge','fine','roundfine']}
    if list((ROOT/'results').glob('roundcheck_*/cycles*')):doc['roundcheck']=Study('roundcheck')
    pairs=[]
    for label in ['validation','edge','fine','roundcheck','roundfine']:
        if label not in doc:continue
        d=doc[label]
        for group in d.cfg['configs']:
            for alt in group[1:]:
                pairs+=d.compare(alt['pill'],group[0]['name'],alt['name'])
    counts=[d.stats(p,v,first) for d in doc.values() for p,v in d.groups for first in ([True,False] if d.cycles>1 else [True])]
    checks=step_checks(doc['validation'],doc['fine'])+step_checks(doc['roundcheck'],doc['roundfine'])
    for repeated,origin in [('examples','rescreen'),('coindemo','edge')]:
        d=Study(repeated)
        for pair,sets in d.groups.items():
            for seed,rs in sets.items():
                assert rs==doc[origin].groups[pair][seed],(repeated,pair,seed)
    print('Change in outcome',sum(x['changed_outcome'] for x in checks), 'clean classification',sum(x['changed_clean'] for x in checks))
    print('Solver cap samples in all audited batches',sum(int(r['batch_limit_samples']) for d in doc.values() for r in d.all if r['turn']=='1'),
          sum(int(r['batch_samples']) for d in doc.values() for r in d.all if r['turn']=='1'))
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    path=ROOT/f'tables_{stamp}';path.mkdir()
    for name,items in [('counts',counts),('paired',pairs),('timestep',checks)]:write(path/f'{name}_{stamp}.csv',items)
    for k,d in doc.items():
        print(k,len(d.all),'turns',len(d.signatures),'starting packs')
    print(path)
if __name__=='__main__':main()

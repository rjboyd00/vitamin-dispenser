"""Audit raw trial counts, paired seeds, and failure modes. Requires NumPy only."""
import csv, gzip, json
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime
import numpy as np
HERE=Path(__file__).resolve().parent
def failure(r):
    if int(r['code']):return 'solver'
    if r['clean']=='1':return 'clean'
    if r['seated']=='0':return 'lead'
    if r['clear']=='0':return 'follower'
    if r['armed']=='0':return 'inhibit'
    if r['released']=='0':return 'closure'
    if float(r['passage_s'])<=0:return 'exit'
    if r['second']=='1' or r['retained']=='0':return 'retention'
    return 'contact'
class Group:
    def __init__(self):
        self.data={}
        self.flags=Counter()
        self.peaks=Counter()
        self.outcomes=Counter()
    def add(self,r):
        case,row,seed=map(int,(r['case'],r['row'],r['seed']))
        key=(case,row,seed)
        assert key not in self.data
        self.data[key]=int(r['clean'])
        assert float(r['initial_mm'])<=.00001
        self.outcomes[failure(r)]+=1
        for k,limit in [('blade_peak_N',.5),('opposing_s',.01),('penetration_mm',.25000001),('shoe_peak_N',.5),('second',1.)]:
            val=float(r[k])
            assert np.isfinite(val) and val>=0
            self.flags[k]+=int(val>=limit)
            self.peaks[k]=max(self.peaks[k],val)
        self.flags['floor_opened']+=int(r['released'])
    def stats(self):
        return dict(n=len(self.data),meshes=len({k[1]for k in self.data}),cases=len({k[0]for k in self.data}),
            cases_with_miss=len({k[0]for k,x in self.data.items()if not x}),outcomes=self.outcomes,flags=self.flags,maxima=self.peaks)
def contrast(a,b):
    assert a.data.keys()==b.data.keys()
    delta=Counter(); sizes=Counter(); wins=Counter()
    for key,prior in a.data.items():
        row=key[1]
        diff=b.data[key]-prior
        wins[diff]+=1;delta[row]+=diff;sizes[row]+=1
    d,n=np.array([list(x.values())for x in [delta,sizes]])
    rng=np.random.default_rng(8056)
    equal=[];values=[]
    for j in range(50):
        i=rng.integers(0,len(n),size=(80,len(n)))
        values.extend(100*d[i].sum(axis=1)/n[i].sum(axis=1))
        equal.extend(100*(d[i]/n[i]).mean(axis=1))
    return dict(pairs=len(a.data),gain=wins[1],lost=wins[-1],clusters=len(n),equal_mesh_pp=100*np.mean(d/n),equal_mesh_interval=np.quantile(equal,[.025,.975]).tolist(),pp=100*d.sum()/n.sum(),interval=np.quantile(values,[.025,.975]).tolist())
class Study:
    def __init__(self):
        self.groups=defaultdict(Group);self.files={}
    def read(self,tag,total):
        files=list(HERE.glob(tag+'_*.csv.gz'))
        assert len(files)==1,files
        path=files[0]
        with gzip.open(path,'rt')as stream:
            for j,r in enumerate(csv.DictReader(stream),1):
                if tag in ('selected','queue'):arm='travel/'+r['stroke']
                elif tag in ('triangle','timingcheck','horizon'):arm=tag+'/'+r['dt']+'/'+r['ms']
                elif tag=='variation':arm='lot/'+r['plan']
                elif tag=='development':arm='dev/'+r['option']
                elif tag=='holdout':arm='hold/'+'/'.join(r[k]for k in ('third','variant','dt','offset','option'))
                elif tag=='crossfeed':arm='lot/side'
                elif tag=='forward':arm='lot/near'
                elif tag=='train':arm='train/'+'/'.join(r[k]for k in ('dt','grip','track','profile'))
                elif tag=='profile':arm='target/'+r['profile']
                else:arm='stress/'+'/'.join(r[k]for k in ('dt','grip','track','profile'))
                self.groups[arm].add(r)
        assert j==total,(path,j,total)
        self.files[path.name]=j
    def run(self):
        for tag,total in [('queue',267057),('selected',38151),('development',2880),('holdout',6720),('variation',76302),('profile',7506),('pressure',5184),('crossfeed',38151),('forward',38151),('train',4608),('triangle',3822),('timingcheck',4368),('horizon',4368)]:
            self.read(tag,total)
        summary={name:g.stats()for name,g in sorted(self.groups.items())}
        for name,g in self.groups.items():
            if name.startswith(('lot/','travel/')):
                assert summary[name]['meshes']==12684 and summary[name]['cases']==12717
                assert set(Counter(k[0]for k in g.data).values())=={3}
            if name.startswith('travel/'):assert g.data.keys()==self.groups['travel/6'].data.keys()
        pairs=[('travel/6','travel/8'),('lot/7','lot/10'),('lot/10','lot/side'),('lot/10','lot/near')]
        for key in self.groups:
            if key.endswith('/90'):pairs.append((key,key[:-2]+'35'))
            if key.endswith('/reference'):pairs.append((key,key.replace('reference','gentle8')))
            if key.endswith('/0_0_base'):
                pairs.extend((key,key.replace('0_0_base',option))for option in ['0_1_base','0_1_side'] if key.replace('0_0_base',option) in self.groups)
        tests={a+' -> '+b:contrast(self.groups[a],self.groups[b]) for a,b in sorted(pairs)}
        import sys
        sys.path.insert(0,str(HERE.parent/'library'))
        from catalog_261231_1610 import Catalog
        library=Catalog(extended=True)
        family=defaultdict(Counter)
        for tag in ('forward','crossfeed','variation','train'):
            with gzip.open(next(HERE.glob(tag+'_*.csv.gz')),'rt')as f:
                for r in csv.DictReader(f):
                    case=library.cases[int(r['case'])]
                    assert case['id']==int(r['row'])
                    name=tag+('/'+r['plan'] if tag=='variation' else '/'+r['profile']+'/'+r['dt']+'/'+r['grip'] if tag=='train' else '')
                    family[name+'/'+case['shape']][failure(r)]+=1
        def timing(filename):
            with gzip.open(next(HERE.glob(filename+'_*.csv.gz')),'rt')as f:
                return {(r['case'],r['seed'],r['ms'],r['dt']):r for r in csv.DictReader(f)}
        first,second=timing('timingcheck'),timing('horizon')
        assert first.keys()==second.keys()
        recovery=defaultdict(Counter)
        for k,r in first.items():
            x=second[k]
            assert all(r[f]==x[f]for f in ['nose_mm','armed','released','rear_mm'])
            if float(r['passage_s'])>0:assert r['passage_s']==x['passage_s']
            a=recovery[r['dt']+'/'+r['ms']]
            if failure(r)=='exit':a['initial_incomplete']+=1
            if failure(r)=='exit' and int(x['clean']):a['late_clean']+=1
            if int(r['clean']) and not int(x['clean']):a['late_flag']+=1
            if int(r['clean']) and float(r['passage_s'])<=.3900001+int(r['ms'])*.001:a['clean_by_90ms_after_open']+=1
        report=dict(family=family,recovery=recovery,files=self.files,total=sum(self.files.values()),groups=summary,paired=tests)
        out=HERE/datetime.now().strftime('evidence_%y%m%d_%H%M.json')
        with out.open('x') as f:json.dump(report,f,indent=2)
        print(out.name,report['total'])
        for name,v in summary.items():
            if name.startswith(('lot/','travel/','hold/','stress/','train/','triangle/','timingcheck/','horizon/')):print(name,v['outcomes'],v['cases_with_miss'])
        for name,v in tests.items():
            if name.startswith(('travel','lot','hold/1/slick','stress/','train/','triangle/','timingcheck/','horizon/')):print(name,v)
if __name__=='__main__':Study().run()

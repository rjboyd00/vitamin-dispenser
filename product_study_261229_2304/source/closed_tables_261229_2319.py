"""Validate matched trials, replays, and denominators. Rebuild CSVs from archived results."""
from collections import defaultdict,Counter
from select_261229_2308 import clean,choose,DATA,model,ROOT,csv
from datetime import datetime
import numpy as np,json,statistics
MODES=['common','rotor','guided','bare','edge']
def flagged(r):return int(r['pinch_ms'])>=10
def result(r):return r['status'],int(r['drops'])

class Study:
    def __init__(self,tag):
        self.tag=tag
        self.path=sorted((ROOT/'results').glob(tag+'_*'))[0]
        self.doc=json.loads(next(self.path.glob('config*json')).read_text())
        self.seeds=self.doc['seeds']
        self.n=self.doc['turns']
        self.config={(c['pill'],c['name']):c for group in self.doc['configs'] for c in group}
        self.rows=list(csv.DictReader(next(self.path.glob('cycles*csv')).open()))
        self.groups=defaultdict(lambda:defaultdict(list))
        self.signatures={}
        for r in self.rows:
            pill,v,s=r['pill'],r['design'],int(r['seed'])
            self.groups[pill,v][s].append(r)
            assert self.signatures.setdefault((pill,s),r['start_signature'])==r['start_signature']
            assert not r['warnings'] and not int(r['packing_warnings']) and not int(r['trial_warnings'])
        assert set(self.groups)==set(self.config)
        for k,d in self.groups.items():
            assert sorted(d)==self.seeds
            for seed,seq in d.items():
                assert len(seq)==self.n or seq[-1]['status']!='complete'
                left=int(seq[0]['pieces'])
                seen=set()
                for i,r in enumerate(seq):
                    assert i+1==int(r['turn']) and left==int(r['stock'])
                    assert not i or seq[i-1]['status']=='complete'
                    assert int(r['light_ms'])>=int(r['pinch_ms'])>=int(r['heavy_ms'])
                    ids=set(map(int,r['exits'].split()))
                    assert len(ids)==int(r['drops']) and not ids&seen
                    assert all(0<=z<int(r['pieces']) for z in ids)
                    left-=len(ids)
                    seen.update(ids)
    def summary(self,p,v):
        seq=list(self.groups[p,v].values())
        a=[t[0] for t in seq]
        allr=sum(seq,[])
        c=self.config[p,v]
        row=dict(study=self.tag,pill=p,mode=v,starts=len(seq),commands_requested=self.n,
                 full_clean=sum(len(t)==self.n and all(map(clean,t)) for t in seq),
                 min_stock=min(int(r['pieces']) for r in a),max_stock=max(int(r['pieces']) for r in a),
                 slot_length=c['span'],slot_width=round(2*c['r'],3),depth=round(22-c['seat'],3),guide_gap=c['lane'])
        for key,rs in [('first',a),('all',allr)]:
            counters=dict(attempts=len(rs),clean=sum(map(clean,rs)),singles=sum(result(r)==('complete',1) for r in rs),
                empty=sum(result(r)==('complete',0) for r in rs),multi=sum(int(r['drops'])>1 for r in rs),
                stalled=sum(r['status']=='stall' for r in rs),timeout=sum(r['status']=='timeout' for r in rs),
                pinch=sum(map(flagged,rs)),light=sum(int(r['light_ms'])>=10 for r in rs),heavy=sum(int(r['heavy_ms'])>=10 for r in rs),
                stop_with_exit=sum(r['status']!='complete' and int(r['drops'])>0 for r in rs),
                overlap_mm=max(float(r['max_overlap_mm']) for r in rs))
            row.update({key+'_'+name:x for name,x in counters.items()})
        return row

def collect():
    studies={k:Study('closed'+k) for k in ['matrix','rounds','step','sizes','play']}
    matrix=studies['matrix']
    merged=matrix.groups
    assert len(matrix.config)==40 and len(matrix.signatures)==96
    assert len(studies['rounds'].signatures)==20
    for k,sig in studies['step'].signatures.items():
        assert matrix.signatures[k]==sig,k
    for p in DATA:
        for left,right in [('rotor','guided'),('bare','edge')]:
            a,b=[matrix.config[p,k] for k in (left,right)]
            assert {k for k in a if a[k]!=b[k]}=={'guide','lane','name'}
    for tag in ('closedfilms','sealedfilm','closedreplay'):
        check=Study(tag)
        for k,ds in check.groups.items():
            for seed,t in ds.items():
                ref=merged[k][seed][0]
                assert {key for key in ref if ref[key]!=t[0][key]} <= {'batch_limit_samples','batch_samples'},(tag,k,seed)
    cases=studies['rounds'].config
    for (p,m),cfg in cases.items():
        drum='adderall' if m=='all9' else p
        plate='adderall' if m in ('all9','covers9') else p
        for k in ('r','seat','span','flare','flare_z'):
            assert cfg[k]==matrix.config[drum,'edge'][k],(m,k)
        assert cfg['lane']==matrix.config[plate,'bare' if m=='unguided' else 'edge']['lane']
    assert studies['play'].signatures==studies['rounds'].signatures
    for (p,mode),a in studies['play'].config.items():
        b=cases[p,'covers9' if p=='far5' else 'dedicated']
        assert {k for k in a if a[k]!=b.get(k)}=={'name','offset_y'}
        assert a['offset_y']==(-.4 if mode=='front' else .4)
    for study in studies.values():
        assert all(c['sealed'] for c in study.config.values())
        for r in study.rows:
            crossing=json.loads(r['chute_txyz'])
            assert set(crossing)==set(r['exits'].split())
            for t,x,y,z in crossing.values():
                assert float(r['start'])<=t<=float(r['end']) and abs(x)<=7 and abs(y)<=15.2 and -31<=z<=-29
    return studies,merged

def paired(merged,p,a,b,metric):
    f={'first':lambda t:clean(t[0]),'both':lambda t:len(t)==2 and all(map(clean,t)),
       'any_stop':lambda t:t[-1]['status']!='complete','any_flag':lambda t:any(map(flagged,t)),
       'any_multi':lambda t:any(int(r['drops'])>1 for r in t)}[metric]
    seeds=sorted(merged[p,a])
    x,y=[np.array([int(f(merged[p,v][s])) for s in seeds]) for v in (a,b)]
    diff=y-x
    lo,hi=np.quantile(np.random.default_rng(882).choice(diff,(20000,len(diff))).mean(axis=1),[.025,.975])
    return dict(pill=p,a=a,b=b,metric=metric,n=len(seeds),a_count=sum(x),b_count=sum(y),a_only=sum(diff<0),
                b_only=sum(diff>0),both=sum((x+y)==2),neither=sum((x+y)==0),delta=diff.mean(),lo=lo,hi=hi)
def refine(studies,merged):
    out=[]
    fine=studies['step']
    for p,v in choose().items():
        pairs=[(merged[p,v][s][0],fine.groups[p,v][s][0]) for s in fine.seeds]
        out.append(dict(pill=p,mode=v,n=len(pairs),nominal=sum(clean(x) for x,y in pairs),fine=sum(clean(y) for x,y in pairs),
               outcome_changed=sum(result(x)!=result(y) for x,y in pairs),clean_changed=sum(clean(x)!=clean(y) for x,y in pairs),
               flag_changed=sum(flagged(x)!=flagged(y) for x,y in pairs)))
    return out
def write(path,records):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
def main():
    studies,merged=collect()
    rows=[d.summary(*k) for tag,d in studies.items() if tag!='demo' for k in d.groups]
    pairs=[paired(merged,p,a,b,k) for p,v in choose().items() for a,b in dict.fromkeys(
        [('common',v),('common','rotor'),('rotor','guided'),('bare','edge'),('rotor','bare')]) for k in ('first','both','any_stop','any_flag','any_multi')]
    pairs.extend(paired(studies['rounds'].groups,p,a,b,k)
        for p,a,b in [('far5','unguided','dedicated'),('adderall','unguided','dedicated'),
                      ('far5','dedicated','covers9'),('far5','all9','covers9')]
        for k in ('first','both','any_stop','any_flag','any_multi'))
    step=refine(studies,merged)
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/f'closed_tables_{stamp}';folder.mkdir()
    for tag,records in [('outcomes',rows),('paired',pairs),('step',step)]:write(folder/f'{tag}_{stamp}.csv',records)
    print(folder)
    for tag,d in studies.items():
        a=[r for r in d.rows if r['turn']=='1']
        print(tag,len(d.rows),'commands',len(d.signatures),'fill IDs',max(float(r['max_overlap_mm']) for r in d.rows),
              'cap',sum(int(r['batch_limit_samples']) for r in a),sum(int(r['batch_samples']) for r in a))
    print('time step',*[sum(r[k] for r in step) for k in ['n','nominal','fine','outcome_changed','clean_changed']])
if __name__=='__main__':main()

"""Consistency checks, per-pile statistics, and paired estimates."""
from score_261229_2331 import get,score,clean,group,ROOT,csv,json,Counter
from datetime import datetime
import numpy as np
import sys

def passes(q):
    return len(q)>=2 and clean(q[0]) and clean(q[1])

def metrics(seq):
    first=[q[0] for q in seq]
    allrows=[r for q in seq for r in q]
    keys=['n','clean','stall','timeout','empty','multi','flags']
    summary=dict(zip(keys,score(first)))
    at=[r for r in first if int(r['at_top'])]
    near=[r for r in at if float(r['lowest_z'])<=25]
    a=[float(r['lowest_deg']) for r in near]
    b=[r for r in at if float(r['start_z'])<=30 and float(r['start_deg'])<=15]
    arrivals=[r for r in first if r['arrival_s'] and float(r['arrival_s'])<=float(r['pause'])]
    seated=[r for r in at if int(r['seated'])]
    summary.update(two=sum(map(passes,seq)),inlet=len(arrivals),paused=len(at),aligned_before=len(b),near=len(near),
                   aligned=sum(int(r['near_aligned']) for r in at),median_angle=round(float(np.median(a)),2) if a else '',
                   seated=len(seated),stalled_seated=sum(r['status']=='stall' for r in seated),
                   exit_seated=sum(clean(r) for r in seated),other_pinch=sum(r['status']=='complete' and r['drops']=='1' and int(r['pinch_ms'])>=10 for r in first))
    summary.update(dict(zip(['all_'+k for k in keys],score(allrows))))
    summary.update(lock_fail=sum(r['status']=='off_center' for r in first),all_lock_fail=sum(r['status']=='off_center' for r in allrows))
    return summary

class Registry:
    def __init__(self,tags):
        self.by={}
        self.starts={}
        self.setup={}
        self.pause={}
        self.shapes=set()
        self.totals=[]
        self.diagnostics=[]
        for tag in tags:
            self.read(tag)
    def read(self,tag):
        folder,=(ROOT/'results').glob(tag+'_*')
        doc=json.loads(next(folder.glob('config*.json')).read_text())
        c={(x['pill'],x['name']):x for x in doc['configs']}
        rows=get(tag)
        sets=group(rows,lambda r:(r['pill'],r['design'],int(r['seed'])))
        assert set(sets)=={(p,k,i) for p,k in c for i in doc['seeds']}
        for (p,k,i),series in sets.items():
            cfg=c[p,k]
            self.shapes.add(tuple(cfg[x] for x in ('shape','length','diameter','thickness')))
            self.setup[tag,p,k]=cfg
            assert len(series)==doc['turns'] or series[-1]['status']!='complete'
            seen=set()
            for j,r in enumerate(series,1):
                assert not r['warnings'] and int(r['batch_limit_samples'])==0
                assert int(r['turn'])==j and 0<int(r['stock'])==int(r['pieces'])-len(seen)
                assert self.starts.setdefault((p,i),r['start_signature'])==r['start_signature']
                if j==1:
                    m=cfg['motion']
                    # A motion treatment must begin with the same complete state in that treatment's hardware.
                    a=(p,i,json.dumps({u:v for u,v in cfg.items() if u not in ('motion','name')},sort_keys=True))
                    assert self.pause.setdefault(a,r['pause_signature'])==r['pause_signature']
                assert r['status'] in ('stall','timeout','complete','off_center') and (r['status']=='complete' or j==len(series))
                assert int(r['light_ms'])>=int(r['pinch_ms'])>=int(r['heavy_ms'])
                assert float(r['travel_y'])<.4 and float(r['travel_z'])<.44
                assert (r['status']=='off_center')==(float(r['return_mm'])>=.025 or float(r['return_mm_s'])>=1.)
                assert float(r['peak_drive_N'])<=4.
                if cfg['motion']=='fixed':assert float(r['travel_y'])==float(r['travel_z'])==0
                ids=set(r['exits'].split());xyz=json.loads(r['chute_txyz'])
                assert ids==set(xyz) and not seen&ids and len(ids)==int(r['drops'])
                for u,(t,x,y,z) in xyz.items():
                    assert float(r['start'])<=t<=float(r['end']) and -31<=z<=-29 and abs(x)<=7 and abs(y)<=15.2
                    assert 0<=int(u)<int(r['pieces'])
                seen.update(ids)
        self.by[tag]=sets
        self.totals.append(dict(study=tag,piles=len({(p,i) for p,k,i in sets}),profiles=len(set(p for p,k,i in sets)),
                                  max_turns=doc['turns'],**metrics(list(sets.values()))))
        def col(f):return np.array([float(r[f]) for r in rows])
        self.diagnostics.append(dict(study=tag,n=len(rows),max_y=col('travel_y').max(),max_z=col('travel_z').max(),
            cap_ms=col('saturated_ms').sum(),peak_N=col('peak_drive_N').max(),worst_centering=col('return_mm').max(),
            worst_return_speed=col('return_mm_s').max(),p95_overlap=np.quantile(col('rotor_overlap_mm'),.95),
            worst_overlap=col('rotor_overlap_mm').max(),min_stock=int(col('pieces').min()),max_stock=int(col('pieces').max())))
    def seq(self,tag,key,subset='all'):
        data={}
        for t in tag.split('+'):
            for (p,k,i),s in self.by[t].items():
                if k!=key:continue
                c=self.setup[t,p,k]
                if subset=='long' and (c['shape']!='capsule' or c['length']<21):continue
                if subset=='oil' and p!='oil':continue
                if subset=='short' and (c['shape']!='capsule' or c['length']>=21):continue
                assert (p,i) not in data
                data[p,i]=s
        assert data,(tag,key,subset)
        return data
    def contrast(self,t,x,y,subset='all',second=True):
        a,b=self.seq(t,x,subset),self.seq(t,y,subset)
        assert a.keys()==b.keys()
        for endpoint,measure in [('first',lambda s:clean(s[0])),('two',passes),('aligned',lambda s:int(s[0]['near_aligned'])),('stall',lambda s:s[0]['status']=='stall')]:
            if endpoint=='two' and not second:continue
            v=np.array([(int(measure(a[k])),int(measure(b[k]))) for k in sorted(a)])
            ng=len({p for p,i in a})
            assert v.shape[0]%ng==0
            # Conditional on the profiles in this panel. Paired fills are resampled within each profile.
            diff=(v[:,1]-v[:,0]).reshape(ng,-1)
            rng=np.random.default_rng(131)
            boot=0
            for row in diff:
                boot=boot+row[rng.integers(0,len(row),(20000,len(row)))].sum(axis=1)
            lo,hi=np.percentile(boot/len(v),[2.5,97.5])
            yield dict(study=t,selection=subset,reference=x,test=y,measure=endpoint,n=len(v),before=v[:,0].sum(),after=v[:,1].sum(),
                       gains=(diff==1).sum(),losses=(diff==-1).sum(),delta=round(float(diff.mean()),5),lo=round(lo,5),hi=round(hi,5))
    def summarize(self):
        for tag,sets in self.by.items():
            for mode,fn in [('design',lambda k:k[1]),('profile',lambda k:k[1]+' / '+k[0])]:
                for name,g in sorted(group(list(sets),fn).items()):
                    yield dict(study=tag,section=mode,name=name,**metrics([sets[k] for k in g]))
            if tag=='screen':
                for col,index in [('chute',0),('pocket',1)]:
                    for k,ss in sorted(group(list(sets),lambda k:k[1].split('.')[index]).items()):
                        yield dict(study=tag,section=col,name=k,**metrics([sets[q] for q in ss]))

if __name__=='__main__':
    test=Registry(sys.argv[1:])
    for x in test.totals:print(x)
    for x in test.summarize():
        if x['section']=='design':print(*[x[k] for k in ['study','name','n','clean','two','aligned','seated','stall','flags','empty','all_multi']])

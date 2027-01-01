"""Verify complete sequences and the original packing keys, then pair outcomes by profile and fill."""
from tally_261230_0135 import *
from datetime import datetime
import numpy as np

def read(file):
    with file.open() as h:
        return [{k:numeric(v) for k,v in r.items()} for r in csv.DictReader(h)]
def sequences(rs):
    return collect(rs,'pill seed')
def both(seq):
    return len(seq)>=2 and all(map(clean,seq[:2]))
def event(rs):
    pairs=sequences(rs)
    assert all([r['turn'] for r in v]==list(range(1,len(v)+1)) for v in pairs.values())
    passes=[r for r in rs if r.get('entries')]
    first=[r for r in passes if r['turn']==1]
    return dict(five=sum(len(v)==5 and all(map(clean,v)) for v in pairs.values()) if any(r["turn"]==5 for r in rs) else "",piles=len(pairs),first=sum(clean(v[0]) for v in pairs.values()),both=sum(map(both,pairs.values())),
        turns=len(rs),clean=sum(map(clean,rs)),empty=sum(r['status']=='complete' and not r['drops'] for r in rs),
        stalls=sum(r['status']=='stall' for r in rs),veto=sum(r['status']=='inhibit' for r in rs),
        other_stops=sum(r['status'] not in ('stall','inhibit','complete') for r in rs),
        flags=sum(r['pinch_ms']>=10 for r in rs),multiple=sum(r['drops']>1 for r in rs),
        lined=sum(r['lined'] for r in passes),passing=sum(r['entries'] for r in passes),
        first_aligned=sum(float(str(r['approach_deg']).split()[0])<=15 for r in first),first_crossings=len(first),
        seated=sum(r['seated'] for r in rs),queue_contact=sum((r.get('follower_wheel_ms') or 0)>0 for r in rs)
        if 'follower_wheel_ms' in rs[0] else '',max_overlap=max(r['max_overlap_mm'] for r in rs),
        reloaded=sum(r.get('retry') or 0 for r in rs),recovered=sum(bool(r.get('retry')) and clean(r) for r in rs))

def paired(control,test):
    a,b=sequences(control),sequences(test)
    assert set(a)==set(b)
    p=sorted({k[0] for k in a})
    D=np.array([[int(both(b[k]))-int(both(a[k])) for k in sorted(a) if k[0]==name] for name in p])
    # Each row keeps the shape. Sample matched fill IDs with replacement.
    gen=np.random.default_rng(47)
    sample=gen.integers(D.shape[1],size=(20000,*D.shape))
    dist=D[np.arange(len(p))[None,:,None],sample].mean((1,2))
    lo,hi=np.percentile(dist,[2.5,97.5])
    return dict(gains=int((D==1).sum()),losses=int((D==-1).sum()),difference=round(D.mean()*100,2),
                lower=round(100*lo,2),upper=round(100*hi,2))
def dump(path,rs):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
    assert len(read(path))==len(rs)

class Study:
    def __init__(self):
        self.batches={}
        self.sig={}
        self.detail=[]
        self.summary=[]
        self.contrasts=[]
        self.replays=0
        for folder in sorted((ROOT/'results').glob('*')):
            self.add(folder.name.split('_')[0],next(folder.glob('cycles*csv')),next(folder.glob('config*json')))
        for tag,pat in [('disk','disc/run_261230_0143'),('diskroof','disc/roof_261230_0146'),('rotary','rotary/runs_261230_0144')]:
            folder=ROOT/pat
            self.add(tag,next(folder.glob('cycles*csv')),next(folder.glob('config*json')))
        for path in sorted((ROOT/'groove').glob('groove_cycles*csv')):
            self.add('groove',path,path.with_name(path.name.replace('cycles','config')).with_suffix('.json'))
        for tag,rows in self.batches.items():
            for (name,),rs in sorted(collect(rows,'design').items()):
                self.summary.append(dict(batch=tag,design=name,**event(rs)))
                for (p,),s in sorted(collect(rs,'pill').items()):
                    self.detail.append(dict(batch=tag,design=name,pill=p,**event(s)))
        self.base=self.get('fresh challenge','still.free')
        self.flat=self.get('rail transfer flat','flat')
        self.roof=self.get('rail transfer challenge','roof')
        self.tall=self.get("hood taller","roof.tall")
        assert all(len(sequences(a))==72 for a in (self.base,self.flat,self.roof,self.tall))
        for label,a,b in [('roof minus flat',self.flat,self.roof),('roof minus vertical',self.base,self.roof),
                           ('taller minus vertical',self.base,self.tall),('taller minus flat',self.flat,self.tall),('taller minus roof',self.roof,self.tall),
                           ('flat minus vertical',self.base,self.flat),
                           ('flared disk minus vertical',self.get('fresh','still.free'),self.get('disk','disk.flare')),
                           ('covered disk minus covered drum',self.get('rail','roof'),self.get('diskroof','roof.disk.flare'))]:
            self.contrasts.append(dict(comparison=label,**paired(a,b)))
    def add(self,tag,path,config):
        spec=json.loads(config.read_text())
        src=read(path)
        assert len(src)>0
        groups=collect(src,'design pill seed')
        assert len(groups)==len(spec['configs'])*len(spec['seeds']),(path,len(groups))
        for (name,p,seed),rs in groups.items():
            assert len(rs)==spec['turns'] or rs[-1]['status']!='complete'
            assert all(r['status']=='complete' for r in rs[:-1])
            assert rs[0]['pieces']==16
            for r in rs:
                assert not r['warnings'] and not r['batch_limit_samples']
                assert r['start_signature']==self.sig.setdefault((p,seed),r['start_signature'])
                assert set(json.loads(r['chute_txyz']))==set(str(r['exits']).split())
                assert len(json.loads(r['chute_txyz']))==r['drops']
                if r.get('entries'):
                    angles=list(map(float,str(r['approach_deg']).split()))
                    assert len(angles)==r['entries'] and sum(v<=15 for v in angles)==r['lined']
            if tag=='groove' and name=='still.free':
                self.replays+=len(rs)
                prior=[row for row in self.batches['fresh'] if (row['design'],row['pill'],row['seed'])==(name,p,seed)][:2]
                assert all(all(row[k]==u[k] for k in row.keys()&u.keys()) for row,u in zip(prior,rs,strict=True))
        self.batches.setdefault(tag,[]).extend(src)
    def get(self,tags,name,n=2,lo=0,hi=10000):
        return [r for tag in tags.split() for r in self.batches[tag] if r['design']==name and r['turn']<=n and lo<=r['seed']<=hi]
    def save(self):
        stamp=datetime.now().strftime('%y%m%d_%H%M')
        root=ROOT/'analysis'
        dump(root/f'batches_{stamp}.csv',self.summary)
        dump(root/f'profiles_{stamp}.csv',self.detail)
        dump(root/f'paired_{stamp}.csv',self.contrasts)
        dump(root/f'feeds_{stamp}.csv',[dict(feed=k,**event(rs)) for k,rs in zip(['vertical','flat','covered','taller'],[self.base,self.flat,self.roof,self.tall])])
        info=dict(turns=sum(len(rs) for rs in self.batches.values())-self.replays,replays_excluded=self.replays,
                  distinct_fills=len(self.sig),by_batch={tag:len(rs) for tag,rs in self.batches.items()},
                  multiples=sum(r['drops']>1 for rs in self.batches.values() for r in rs))
        print(info,self.contrasts)
        (root/f'verification_{stamp}.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':Study().save()

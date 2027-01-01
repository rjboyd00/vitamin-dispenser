"""Verify every completed start. Compare like with like and preserve within-pile correlation."""
from tally_261230_0135 import *
from datetime import datetime
import numpy as np, hashlib,math
from statistics import median

PHASES=['screen','follow','transition','cross','lip','verify','sensitivity','relief']
TRAIN=['BA1','BF1','BH1','BI1','BJ1','size00']
def ok(r):
    return bool(clean(r) and r['seated'] and r['lip_matches'] and str(r['candidate'])==str(r['exits']) and r.get('clear_now',r['tail_clear']))
def seqs(rs):return collect(rs,'design pill seed')
def streak(v,n,f=ok):return len(v)>=n and all(map(f,v[:n]))
def counts(rs,n):
    ss=seqs(rs)
    a=[s[0] for s in ss.values()];e=[r for r in rs if r['seated']]
    angles=[r['first_angle'] for r in a if r['first_angle']!='']
    return dict(starts=len(ss),first=sum(map(ok,a)),first_clean=sum(map(clean,a)),
        pairs=sum(streak(v,2) for v in ss.values()) if n>=2 else '',
        all_ok=sum(streak(v,n) for v in ss.values()),all_clean=sum(streak(v,n,clean) for v in ss.values()),
        attempts=len(rs),passed=sum(map(ok,rs)),clean=sum(map(clean,rs)),
        misses=sum(r['status']=='complete' and not r['drops'] for r in rs),
        stalls=sum(r['status']=='stall' for r in rs),other_stops=sum(r['status'] not in ['stall','complete'] for r in rs),
        multiple=sum(r['drops']>1 for r in rs),warnings_pinch=sum(r['pinch_ms']>=10 for r in rs),
        arrived=len(angles),aligned=sum(t<=15 for t in angles),median_angle=round(median(angles),2) if angles else '',
        seated=len(e),contact=sum(r['follower_wheel_ms']>0 for r in e),
        peak_overlap=max(r['max_overlap_mm'] for r in rs),rotor_overlap=max(r['rotor_overlap_mm'] for r in rs))
def paired(a,b,n=5):
    x,y=[collect(v,'pill seed') for v in (a,b)]
    assert set(x)==set(y)
    prog=np.array([[int(streak(y[k],n))-int(streak(x[k],n)) for k in sorted(x) if k[0]==p] for p in sorted(set(k[0] for k in x))])
    rng=np.random.default_rng(314159)
    ix=rng.integers(0,prog.shape[1],(20000,*prog.shape))
    diff=prog[np.arange(len(prog))[None,:,None],ix].mean((1,2))*100
    return dict(gained=int((prog>0).sum()),lost=int((prog<0).sum()),pp=round(float(100*prog.mean()),2),
                lower=round(float(np.percentile(diff,2.5)),2),upper=round(float(np.percentile(diff,97.5)),2))

def geometry(c):
    keys='grade toe_grade toe_len lip_z bank flat_half gap_z roof_path lane left right span seat flanks'.split()
    spec={k:c[k] for k in keys}
    spec['fence']=c.get('fence',0)
    if spec['fence']:spec['fence_gap']=c['fence_gap']
    return json.dumps(json.loads(json.dumps(spec),parse_int=float),sort_keys=True)
def describe(c):
    return dict(slope=round(math.degrees(math.atan(c['grade'])),2),end_slope=round(math.degrees(math.atan(c['toe_grade'])),2),
                length=c['toe_len'],lip_z=c['lip_z'],drop_to_crown=c['lip_z']-22,bank_deg=round(math.degrees(math.atan(c['bank'])),2),
                floor=round(c['flat_half']*2,2),cover=c['gap_z'],inlet=c['roof_path'][0][1] if c['roof_path'] else 0,
                wings=c.get('fence',0),wider=int(c.get('bowl',0)))
def dump(path,rows):
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with path.open() as f:assert len(list(csv.DictReader(f)))==len(rows)

class Study:
    def __init__(self,phases=PHASES):
        self.entries=[];self.details=[];self.inputs={};self.frames={};self.jobs=[];self.packs={}
        designs={};self.outcomes=[];self.links=[]
        for tag in phases:
            folder,=(ROOT/'results').glob(tag+'_2*')
            cfg=json.loads(next(folder.glob('config*.json')).read_text());n=cfg['turns']
            path,=folder.glob('cycles*.csv')
            rows=load(tag)
            configs={(c['name'],c['pill']):c for c in cfg['configs']}
            assert len(configs)==len(cfg['configs'])
            sequences=seqs(rows)
            assert set(sequences)=={(k,p,i) for k,p in configs for i in cfg['seeds']}
            self.frames[tag]=rows
            for (k,p,i),v in sequences.items():
                c=configs[k,p]
                assert len(v)==n or v[-1]['status']!='complete'
                assert all(r['status']=='complete' for r in v[:-1])
                stock=v[0]['pieces']
                assert 5<=stock<=c['fill']
                out=set()
                for ix,r in enumerate(v):
                    assert r['turn']==ix+1 and not r['warnings'] and r['batch_limit_samples']==0
                    assert r['stock']==stock-len(out)
                    assert r['start_signature']==self.packs.setdefault((p,i,c['fill']),r['start_signature'])
                    ids=set(json.loads(r['chute_txyz']))
                    assert ids==set(str(r['exits']).split()) and len(ids)==r['drops'] and not ids&out
                    out.update(ids)
                    if ok(r):
                        e=json.loads(r['at_close'])[str(r['candidate'])]
                        assert e['nose']<=e['center'] and e.get('tail',float('inf'))<=r['end']
                self.outcomes.append(dict(batch=tag,design=k,pill=p,seed=i,retained=stock,scheduled=n,attempted=len(v),
                    clean=''.join('1' if clean(r) else '0' for r in v),verified=''.join('1' if ok(r) else '0' for r in v),
                    outcomes=' '.join(r['status'] if r['status']!='complete' else ('multiple' if r['drops']>1 else 'empty' if r['drops']==0 else 'flag' if r['pinch_ms']>=10 else 'pass' if ok(r) else 'single') for r in v)))
            for (k,),rs in collect(rows,'design').items():
                sm=configs[k,'BH1'];lg=configs[k,'size00']
                pair=geometry(sm)+geometry(lg)
                if tag not in ('sensitivity','relief'):designs.setdefault(pair,[]).append(k)
                key=hashlib.sha256(pair.encode()).hexdigest()[:12]
                summary=dict(batch=tag,design=k,geometry=key,requests=n,**counts(rs,n),**describe(lg),small_cover=sm['gap_z'])
                self.entries.append(summary)
                self.inputs[tag,k]=summary
                for (p,),v in collect(rs,'pill').items():
                    self.details.append(dict(batch=tag,design=k,profile=p,**counts(v,n)))
            self.jobs.append(dict(batch=tag,plans=len(collect(rows,'design')),
                                  starts=len(sequences),turns=len(rows),source=str(path.relative_to(ROOT))))
        self.unique=len(designs)
        self.stats=dict(geometries=self.unique,packs=len(self.packs),starts=len(self.outcomes),commands=sum(x['turns'] for x in self.jobs),
                        multiple=sum(e['multiple'] for e in self.entries),max_overlap=max(e['peak_overlap'] for e in self.entries))
        if 'verify' in phases:
            kset=self.names('verify')
            for k in kset:
                for subset in ('known','extra'):
                    rs=[r for r in self.group('verify',k) if (r['pill'] in TRAIN)==(subset=='known')]
                    self.links.append(dict(design=k,profiles=subset,**counts(rs,5)))
            self.pairs=[dict(control=x,alternative=y,**paired(self.group('verify',x),self.group('verify',y))) for x in kset for y in kset if x!=y]
    def names(self,tag):return [k for a,k in self.inputs if a==tag]
    def group(self,tag,k):return [r for r in self.frames[tag] if r['design']==k]
    def write(self):
        stamp=datetime.now().strftime('%y%m%d_%H%M')
        a=ROOT/'analysis'
        for key,table in [('conditions',self.entries),('by_profile',self.details),('sequences',self.outcomes),('batches',self.jobs),('novelty',self.links),('effects',self.pairs)]:
            dump(a/f'{key}_{stamp}.csv',table)
        (a/f'checks_{stamp}.json').write_text(json.dumps(self.stats,indent=2))
        print(self.stats)
if __name__=='__main__':Study().write()

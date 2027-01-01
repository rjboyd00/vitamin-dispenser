"""Validate every attempted count, experimental pairing, and inventory assignment."""
from datetime import datetime
from score_261229_2331 import *
import numpy as np
KEYS=['R71','U051','A150','U028','U061','U071','A114','A138']
TAGS=['pilot','posture','search','holdout','sensitivity','targets','outside','repeat','sharing','shortlist','tolerance','longforms','named']

def complete(s):
    return len(s)>=2 and all(map(clean,s[:2]))
def rate(g):
    return dict(zip(('commands','clean','stalls','timeouts','empty','multiple','flags'),map(int,score(g))))
def metrics(s):
    r=rate([q[0] for q in s])
    r.update(both=sum(map(complete,s)),five=sum(len(t)==5 and all(map(clean,t)) for t in s))
    r.update({'all_'+k:v for k,v in rate(sum(s,[])).items()})
    return r
def writer(folder,tag,rows,stamp):
    with (folder/f'{tag}_{stamp}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

class Data:
    def __init__(self,tag):
        self.tag=tag
        self.rows=get(tag)
        folder,=(ROOT/'results').glob(tag+'_*')
        self.config=json.loads(next(folder.glob('config*.json')).read_text())
        self.groups=self.config['groups']
        assert not json.loads(next(folder.glob('diagnostics*.json')).read_text())
        self.all=group(self.rows,lambda r:(r['pill'],int(r['seed']),r['design']))
        self.starts={}
        self.envelopes=set()
        self.cfg={}
        for g in self.groups:
            for s in g['seeds']:
                for c in g['configs']:
                    p=c['pill'];k=c['name']
                    key=p,s,k
                    assert key not in self.cfg and c['sealed']
                    self.cfg[key]=c
                    self.envelopes.add(tuple(c[i] for i in ('shape','length','diameter','thickness')))
                    seq=self.all[key]
                    assert len(seq)==g['turns'] or seq[-1]['status']!='complete'
                    stock=int(seq[0]['pieces'])
                    seen=set()
                    for i,r in enumerate(seq,1):
                        assert stock==int(r['stock']) and i==int(r['turn'])
                        assert self.starts.setdefault((p,s),r['start_signature'])==r['start_signature']
                        assert not r['warnings'] and int(r['batch_limit_samples'])==0
                        assert int(r['light_ms'])>=int(r['pinch_ms'])>=int(r['heavy_ms'])
                        assert r['status'] in ('complete','stall','timeout') and (i==len(seq) or r['status']=='complete')
                        ids=set(r['exits'].split())
                        chute=json.loads(r['chute_txyz'])
                        assert set(chute)==ids and len(ids)==int(r['drops']) and not seen&ids
                        for id,(t,x,y,z) in chute.items():
                            assert abs(x)<=7 and abs(y)<=15.2 and -31<=z<=-29 and 0<=int(id)<int(r['pieces'])
                            assert float(r['start'])<=t<=float(r['end'])
                        stock-=len(ids)
                        seen.update(ids)
        assert self.cfg.keys()==self.all.keys()
    def subset(self,**filters):
        return [seq for key,seq in self.all.items() if all(self.cfg[key][k]==v for k,v in filters.items())]
    def by(self,func):
        out=defaultdict(list)
        for key,seq in self.all.items():out[func(self.cfg[key])].append(seq)
        return out

def bootstrap(diff):
    # Each row is one fixed drum. Resample whole profiles, maintaining all their paired fills.
    diff=np.asarray(diff,float)
    assert diff.shape[1]==8
    rng=np.random.default_rng(3551)
    boot=np.mean([r[rng.integers(0,len(r),(20000,len(r)))].mean(axis=1) for r in diff],axis=0)
    lo,hi=np.quantile(boot,[.025,.975])
    return dict(mean=float(diff.mean()),lo=float(lo),hi=float(hi))
def contrasts(d):
    h=d['holdout']; s=d['sensitivity']
    pairs=[]
    def add(metric,x,y):
        assert len(x)==len(y)
        per=defaultdict(lambda:defaultdict(list));a=[];b=[]
        for (p,i,k),seq in x.items():
            ref=y[p,i]
            assert seq[0]['start_signature']==ref[0]['start_signature']
            measure=complete if metric=='tilt_both' else lambda seq:clean(seq[0])
            v,w=int(measure(seq)),int(measure(ref))
            a.append(v);b.append(w)
            per[k.split('.')[0]][p].append(w-v)
        lohi=bootstrap([[np.mean(fills) for fills in per[key].values()] for key in KEYS])
        pairs.append(dict(metric=metric,n=len(a),before=sum(a),after=sum(b),lost=sum(i>j for i,j in zip(a,b)),
            gained=sum(j>i for i,j in zip(a,b)),**lohi))
    for effect in ('tilt_first','tilt_both'):
        add(effect,{k:v for k,v in h.all.items() if k[2].endswith('.0')},{(p,i):v for (p,i,k),v in h.all.items() if k.endswith('.15')})
    for name in ['shelf','fine','mu18','mu46','end']:
        subset={(p,i):seq for (p,i,k),seq in s.all.items() if k.split('.')[1]==name}
        ref={(p,i,k):seq for (p,i,k),seq in h.all.items() if (p,i) in subset and k.endswith('.15' if name=='end' else '.0')}
        # Smaller paired subsets are treated separately.
        if len(ref)==64:add(name,ref,subset)
        else:
            assert len(ref)==32
            diff=[]
            for (p,i,k),seq in ref.items():
                t=subset[p,i];assert seq[0]['start_signature']==t[0]['start_signature']
                diff.append((int(clean(seq[0])),int(clean(t[0]))))
            pairs.append(dict(metric=name,n=len(diff),before=sum(x for x,y in diff),after=sum(y for x,y in diff),
              lost=sum(x>y for x,y in diff),gained=sum(x<y for x,y in diff),mean=np.mean([y-x for x,y in diff]),lo='',hi=''))
    return pairs

def validate():
    d={tag:Data(tag) for tag in TAGS}
    h=d['holdout']
    assert len(d['search'].envelopes)==32 and len(h.envelopes)==64
    assert h.envelopes.isdisjoint(d['search'].envelopes)
    assert len(h.starts)==256 and len(h.all)==512
    assert len(d['outside'].all)==225
    assert set(x['chute'] for x in h.cfg.values())=={'direct'}
    short=d['shortlist']
    assert len(short.envelopes)==48 and not short.envelopes.intersection(set.union(*(t.envelopes for k,t in d.items() if k not in ('shortlist','tolerance'))))
    assert len(short.all)==96 and len(short.starts)==48
    for q in d['sharing'].starts.keys() & d['repeat'].starts.keys():
        assert d['sharing'].starts[q]==d['repeat'].starts[q]
    assert short.starts==d['tolerance'].starts and len(d['tolerance'].all)==96
    assert len(d['sharing'].all)==120 and len(d['named'].all)==96
    assert all(d['targets'].starts[k]==v for k,v in d['named'].starts.items())
    long=d['longforms']
    assert len(long.all)==112 and len(long.envelopes)==25
    before=set.union(*(t.envelopes for k,t in d.items() if k!='longforms'))
    assert len(long.envelopes-before)==24
    assert len(long.starts.keys() & d['repeat'].starts.keys())==8
    for q in long.starts.keys() & d['repeat'].starts.keys():
        assert long.starts[q]==d['repeat'].starts[q]
    return d

def sharing(d):
    # Reuse overlapping controls. Score the first three commands of longer runs.
    for k,opt in [('R90','gap475'),('R90','gap510'),('R90','gap610'),('U051','gap610')]:
        for p in ['far5','jp22','jp07','adderall']:
            study,option=('repeat','direct') if p=='adderall' and opt=='gap510' else ('sharing',opt)
            ss=d[study].subset(pill=p,name=f'{k}.{option}.0')
            assert len(ss)==8
            trials=[q[:3] for q in ss]
            r=metrics(trials)
            yield dict(drum=k,gap_mm=int(opt[3:])/100,pill=p,source=study,
                    three=sum(len(q)==3 and all(map(clean,q)) for q in trials),**r)

def shortstats(d):
    t=d['shortlist']
    for k in ['U028','U051','Both']:
        def select(code):
            return {(p,i):s for (p,i,v),s in t.all.items() if (k=='Both' or v.startswith(k+'.')) and code in v}
        x=select('direct')
        y=select('fine')
        def perturb(opt):
            out={(p,i):s for (p,i,v),s in d['tolerance'].all.items() if (k=='Both' or v.startswith(k+'.')) and opt in v}
            assert x.keys()==out.keys()
            return metrics(list(out.values()))
        still=perturb('.still.')
        end=perturb('.end.')
        assert x.keys()==y.keys()
        a=metrics(list(x.values()));b=metrics(list(y.values()))
        yield dict(drum=k,profiles=len(x),nominal_first=a['clean'],fine_first=b['clean'],
             nominal_both=a['both'],fine_both=b['both'],still_both=still['both'],offset_both=end['both'],
             both_steps=sum(complete(s) and complete(y[j]) for j,s in x.items()),
             changed=sum(complete(s)!=complete(y[j]) for j,s in x.items()),
             nominal_flags=a['all_flags'],fine_flags=b['all_flags'],
             nominal_multiple=a['all_multiple'],fine_multiple=b['all_multiple'])
def form_results(d):
    for p,k,label in [('capsule','A150','Hard capsules'),('softgel','A222','Softgels'),('oil','A222','Fish oil'),('oil','GEL','Fish oil')]:
        t=d['repeat' if k=='GEL' else 'longforms']
        for chute in ('direct','shelf'):
            g=[seq for key,seq in t.all.items() if t.cfg[key]['chute']==chute and t.cfg[key]['drum']==k and
               (key[0]=='oil' if p=='oil' else key[0].startswith('kr') and t.cfg[key]['shape']==p)]
            assert len(g)==(8 if p=='oil' else 24)
            yield dict(form=label,drum=k,chute=chute,**metrics(g))
def populations():
    from palette_261229_2333 import registry,geometry,fit,DRUMS
    rows=registry()[1];dims=geometry(rows)
    m=fit(dims,list(DRUMS))[0]
    kits={'pair':['U028','U051'],'core':KEYS[:3],'eight':KEYS,'pair_plus_long':['U028','U051','A150','A222']}
    for name,group in kits.items():
        ok=m[:,[list(DRUMS).index(k) for k in group]].any(axis=1)
        for col in ['form','shape']:
            for cat in sorted(set(r[col] for r in rows)):
                keep=np.array([r[col]==cat for r in rows])
                yield dict(kit=name,keys=' '.join(group),grouping=col,value=cat,screened=int(keep.sum()),fits=int((ok&keep).sum()),fraction=float(ok[keep].mean()))
def menus(d):
    ps=['far10','far5','zetia','zoloft','adderall','d3','multi','oil']
    separate=['U058','R71','U008','U036','R90','A083','VIT','GEL']
    five=['B','R','N','N','B','N','VIT','GEL']
    six_a=['Aflat','R71','U008','Upair','Aflat','Upair','VIT','GEL']
    six_b=['U058','Acommon','U008','Upair','Acommon','Upair','VIT','GEL']
    for name,drums,tilt in [('five',five,0),('five15',five,15),('six_a',six_a,0),('six_b',six_b,0),('six_a_merged15',six_a,15),('six_b_merged15',six_b,15),('eight',separate,0)]:
        allseq=[]
        byid={}
        for p,k in zip(ps,drums):
            special=k in ['Upair','Aflat','Acommon']
            a=tilt if special or name=='five15' else 0
            g=d['named' if special else 'targets'].subset(pill=p,tilt=a,drum=k)
            assert len(g)==8
            allseq.extend(g)
            byid[p]=sum(map(complete,g))
        yield dict(menu=name,n_drums=len(set(drums)),drums=' '.join(drums),**byid,**metrics(allseq))

def main():
    d=validate()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    f=ROOT/f'tables_{stamp}';f.mkdir()
    per=[];totals=[];overlap=[];summary=[]
    for tag,t in d.items():
        summary.append(dict(batch=tag,profiles=len(t.envelopes),piles=len(t.starts),sequences=len(t.all),**rate(t.rows)))
        for (p,mode),g in sorted(t.by(lambda c:(c['pill'],c['name'])).items()):
            c=next(x for x in t.cfg.values() if x['pill']==p and x['name']==mode)
            per.append(dict(study=tag,pill=p,description=c['label'],shape=c['shape'],length=c['length'],width=c['diameter'],
              thickness=c['thickness'],mass_g=c['mass'],design=mode,eligible=c.get('eligible',''),**metrics(g)))
        for key,seq in sorted(t.by(lambda c:c['name']).items()):
            totals.append(dict(study=tag,design=key,**metrics(seq)))
        for field in ['rotor_overlap_mm','max_overlap_mm']:
            z=np.array([float(r[field]) for r in t.rows])
            overlap.append(dict(study=tag,measure=field,median=np.median(z),p95=np.quantile(z,.95),maximum=z.max()))
    for q,rows in [('per_shape',per),('by_design',totals),('overlaps',overlap),('batch',summary),('contrasts',contrasts(d)),('sharing',list(sharing(d))),('shortlist',list(shortstats(d))),('longforms',list(form_results(d))),('population',list(populations())),('named_comparison',list(menus(d)))]:
        writer(f,q,rows,stamp)
    print(f,flush=True)
if __name__=='__main__':main()

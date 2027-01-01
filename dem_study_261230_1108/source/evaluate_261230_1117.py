"""Aggregate in units of intact starts and pair results by their saved starting geometry."""
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime
import math,csv,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DESIGNS=['G140-L04','G140']
STEPS=[50,25,12.5,5]
runs=dict(primary=144,properties=168,confirmation=1152,refinement=384,factorial=1152,original=48)
def load(folder,tag,suffix):
    path,=(ROOT/folder).glob(tag+'_2*.'+suffix)
    if suffix=='json':return json.loads(path.read_text())
    with path.open() as f:return list(csv.DictReader(f))
def read(tag):
    return load('results',tag,'csv')
def write(stamp,tag,rows):
    p=ROOT/'analysis'/f'{tag}_{stamp}.csv'
    with p.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def block(rows,fields):
    d=defaultdict(list)
    for row in rows:d[tuple(row[k] for k in fields.split())].append(row)
    return d
def describe(rows):
    return dict(starts=len(rows),pairs=sum(r['both'] for r in rows),first=sum(r['first'] for r in rows),
                ordered=sum(r['in_order'] for r in rows),turns=sum(r['turns'] for r in rows),
                singles=sum(r['singles'] for r in rows),empty=sum(r['empty'] for r in rows),
                stalls=sum(r['stalls'] for r in rows),multiple=sum(r['multi'] for r in rows),
                flags=sum(r['flags'] for r in rows),other=sum(r['other'] for r in rows),
                max_overlap=round(max(r['peak'] for r in rows),5),max_rotor=round(max(r['rotor'] for r in rows),5))
def summaries(rows,fields):
    return [dict(zip(fields.split(),key),**describe(v)) for key,v in block(rows,fields).items()]
def packmap(rows):
    out={(a['seed'],a['pill']):a['both'] for a in rows}
    assert len(out)==len(rows)
    return out
def match(a,b):
    # Difference = B minus A, with paired resampling by whole seed blocks.
    x,y=packmap(a),packmap(b)
    assert x.keys()==y.keys() and all(z in (0,1) for z in y.values())
    diff=defaultdict(list)
    for key in sorted(x):diff[key[0]].append(y[key]-x[key])
    arr=np.array(list(diff.values()))
    means=arr.mean(1)
    low=high=''
    if len(means)>=8:
        sim=np.random.default_rng(57291).choice(means,(20000,len(means))).mean(1)
        low,high=np.round(np.percentile(sim*100,[2.5,97.5]),2)
    return dict(n=len(x),a=sum(x.values()),b=sum(y.values()),gained=int((arr==1).sum()),
                lost=int((arr==-1).sum()),switches=int((arr!=0).sum()),
                difference_pp=round(100*arr.mean(),2),lower=low,upper=high)
def select(rows,**kw):return [x for x in rows if all(x[k]==v for k,v in kw.items())]
def summarize_one(tag,rows):
    first=rows[0]
    assert len(rows)==2 or (len(rows)==1 and first['status']!='complete')
    assert [int(r['turn']) for r in rows]==list(range(1,len(rows)+1))
    if len(rows)==2:assert first['status']=='complete'
    old=tag=='original'
    flags=0;ordered=0;did=[]
    for r in rows:
        assert not int(r.get('pending',0))
        flag=float(r.get('dense_pinch_ms',r['pinch_ms']))>=10-1e-8
        clean=r['status']=='complete' and int(r['drops'])==1 and not flag
        assert int(r.get('dense_clean',r['clean']))==int(clean)
        did.append(int(clean));flags+=int(flag)
        ordered+=int(clean and int(r['ordered']))
        if not old:
            assert float(r['peak_mm'])<1 and float(r['settle_mm'])<1
            assert int(r['exited'])<int(r['stock'])
            assert (int(r['exited'])==-1)==(int(r['drops'])==0)
    if not old and len(rows)==2 and all(int(r['drops']) for r in rows):assert rows[0]['exited']!=rows[1]['exited']
    return dict(tag=tag,design=first['design'],case=first.get('case','old_solver'),us=float(first['us']),
        pill=first['pill'],seed=int(first['seed']),signature=first.get('signature',first.get('start_signature')),
        wall=float(first.get('wall',.3)),roll=float(first.get('roll',0)),rebound=first.get('rebound',''),
        turns=len(rows),first=did[0],both=int(sum(did)==2),in_order=int(ordered==2),singles=sum(did),
        empty=sum(r['drops']=='0' and r['status']=='complete' for r in rows),
        stalls=sum(r['status']=='stall' for r in rows),flags=flags,multi=sum(int(r['drops'])>1 for r in rows),
        other=sum(r['status'] not in ['stall','complete'] for r in rows),
        peak=max(float(r.get('peak_mm',r.get('max_overlap_mm'))) for r in rows),
        rotor=max(float(r.get('rotor_mm',r.get('rotor_overlap_mm'))) for r in rows))
def records(tags,strict=True):
    packs=load('input','benchmark','json')['packs']+load('input','fresh','json')['packs']
    sig={}
    for p in packs:
        assert p['signature']==hashlib.sha256(np.array(p['q_before_offset'],dtype='<f8').tobytes()).hexdigest()
        sig[p['pill'],p['seed']]=p['signature']
    assert len(sig)==len(set(sig.values()))==204
    seq=[]
    for tag in tags:
        data=read(tag)
        keys='design us pill seed'
        if tag!='original': keys+=' case wall pair roll rebound ramp shake k phase'
        groups=block(data,keys)
        if strict:assert len(groups)==runs[tag],(tag,len(groups))
        for rows in groups.values():
            a=summarize_one(tag,rows)
            assert a['signature']==sig[a['pill'],a['seed']]
            seq.append(a)
    return seq

class Results:
    def __init__(self):
        self.seq=records(runs)
        self.fresh=select(self.seq,case='fresh')
        self.by_design=summaries(self.fresh,'design us')
        self.pairs=[]
        self.variation=[]
        self.cross=[]
        self.factors=[]
        self.extra=[]
        self.engine()
        self.proxies()

    def engine(self):
        def compare(label,a,b):
            self.pairs.append(dict(comparison=label,**match(a,b)))
        for u in STEPS:
            a,b=[select(self.fresh,design=k,us=u) for k in DESIGNS]
            assert len(a)==len(b)==192
            compare(f'Short minus parent at {u}',b,a)
        for k in DESIGNS:
            cells=[select(self.fresh,design=k,us=u) for u in STEPS]
            for i in range(3):compare(f'{k} from {STEPS[i]} to {STEPS[i+1]}',cells[i],cells[i+1])
            for key,v in block(select(self.fresh,design=k),'pill seed').items():
                assert len(v)==4
                bits=''.join(str(r['both']) for r in sorted(v,key=lambda r:-r['us']))
                self.variation.append(dict(design=k,pill=key[0],seed=key[1],by_step=bits,varies=int(len(set(bits))>1)))
        for tag in ('primary','original'):
            cells=[select(self.seq,tag=tag,design='G140-L04',us=u) for u in STEPS[:3]]
            assert all(len(t)==12 for t in cells)
            values=np.array([[v for _,v in sorted(packmap(cell).items())] for cell in cells])
            self.cross.append(dict(solver=tag,coarse=int(values[0].sum()),middle=int(values[1].sum()),
                      fine=int(values[2].sum()),switched=int((values.min(0)!=values.max(0)).sum()),
                      middle_to_fine=int((values[1]!=values[2]).sum())))
        for u in STEPS[:3]:
            a,b=[select(self.seq,tag=t,design='G140-L04',us=u) for t in ('original','primary')]
            compare(f'New minus old solver at {u}',a,b)

    def proxies(self):
        for u in [25,12.5]:
            rows=select(self.seq,tag='factorial',us=u)
            grid=select(rows,case='corner')
            assert len(grid)==384
            base=[v for v in select(self.fresh,design='G140-L04',us=u) if v['seed']<=97504]
            for level in ('wall','roll','rebound'):
                lo,hi=sorted({a[level] for a in grid})
                a,b=[select(grid,**{level:v}) for v in (lo,hi)]
                assert len(a)==len(b)==192
                self.factors.append(dict(us=u,property=level,low=lo,high=hi,n_per=192,
                    low_pairs=sum(v['both'] for v in a),high_pairs=sum(v['both'] for v in b),
                    low_stalls=sum(v['stalls'] for v in a),high_stalls=sum(v['stalls'] for v in b),
                    low_empty=sum(v['empty'] for v in a),high_empty=sum(v['empty'] for v in b)))
            for c in ('direct','long_ramp','phase','midpoint'):
                alt=select(rows,case=c)
                assert len(base)==len(alt)==48
                self.extra.append(dict(us=u,trial=c,**match(base,alt)))
    def write(self):
        s=datetime.now().strftime('%y%m%d_%H%M')
        for tag,values in [('sequences',self.seq),('fresh_outcomes',self.by_design),('comparisons',self.pairs),
              ('switching',self.variation),('solvers',self.cross),('sensitivity',self.factors),('startup',self.extra),
              ('matrix',summaries(self.seq,'tag design case us wall roll rebound')),('batches',summaries(self.seq,'tag')),
              ('profiles',summaries(self.fresh,'design us pill'))]:
            write(s,tag,values)
        print(s,describe([v for v in self.seq if v['tag']!='original']))
if __name__=='__main__':Results().write()

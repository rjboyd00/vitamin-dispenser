"""Re-score original and fresh batches. No calls to the dynamics engine."""
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
import csv,gzip,hashlib,json
import numpy as np

D=Path(__file__).resolve().parent
NAMES=['long','soft','offset_knees']
def read(p):
    with gzip.open(p,'rt')as f:return list(csv.DictReader(f))
def write(p,rows):
    with (D/p).open('x')as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def n(r,k):return int(float(r[k]))
@lru_cache(None)
def fingerprints(key,prior):
    # Independent reproduction of Channels.run calibration and sampled electronics.
    g=np.random.default_rng(178740+key)
    d=np.empty((16,6))
    d[:,:2]=g.uniform(-.12,.12,(16,2))
    d[:,2]=g.uniform(.73,1.,16)
    d[:,3]=g.uniform(.44,.56,16)
    d[:,4]=g.integers(0,4,16)
    d[:,5]=.001
    d[15,0]*=.75
    rng=np.random.default_rng(31030000+key*30+prior)
    values=np.empty((4300,16,2))
    values[:,:,0]=rng.normal(size=(4300,16))
    values[:,:,1]=rng.random((4300,16))
    return tuple(hashlib.sha256(raw).hexdigest()[:20]for raw in
                 [d.tobytes(),d.tobytes()+values[360:660,12:14].tobytes()])
def train(rows):
    a=rows[0]
    prev=0
    want=n(a,'wanted')
    assert want==(2 if a['load']=='last2' else 3)
    assert len(rows)<=want and (len(rows)==want or not n(rows[-1],'next'))
    for j,r in enumerate(rows,1):
        assert n(r,'cmd')==j and n(r,'prior')==prev and n(r,'collected')&prev==0
        prev|=n(r,'collected')
        assert n(r,'sunk')==prev and n(r,'n')-prev.bit_count()==n(r,'remaining')
        assert n(r,'unit')==n(r,'case')+n(r,'rep')*18000
        hardware,samples=fingerprints(n(r,'unit'),n(r,'prior'))
        assert (r.get('hardware') or hardware)==hardware and samples==r['sensor_config']
        if r['variant']!='long':assert n(r,'valid_start')==1
        if n(r,'drive_ok'):
            assert n(r,'screen') and n(r,'through')==n(r,'confirmed')==n(r,'exits_n')==1
    def anyflag(*keys):return int(any(n(r,k)for r in rows for k in keys))
    ans={k:a[k]for k in ['variant','tag','load','case','rep','shape','us','unit','pose']}
    ans.update(first=n(a,'drive_ok'),complete=int(len(rows)==want and all(n(r,'drive_ok')for r in rows)),
        commands=len(rows),first_arrival=n(a,'arrived'),first_guide=int(a['outcome']=='guide'),
        first_entrance=int(a['outcome']=='entrance'),guide=int(any(r['outcome']=='guide' for r in rows)),
        guide_stall=anyflag('guide_stall'),entrance=int(any(r['outcome']=='entrance'for r in rows)),
        numerical=anyflag('numerical'),overload=anyflag('overload'),escape=anyflag('below','outside'),
        force=int(any(max(float(r['shoe_N']),float(r['roller_N']))>=.5 for r in rows)),
        double=int(any(n(r,'through')>1 or n(r,'exits_n')>1 or n(r,'extra') for r in rows)),
        foreign=anyflag('foreign'),uncommanded=anyflag('uncommanded'),wrong=anyflag('wrong'),
        spurious=anyflag('spurious'),missed=anyflag('missed'),
        count_mismatch=int(any(n(r,'through')!=n(r,'confirmed') for r in rows)),
        unchecked=int(any(n(r,'through') and not n(r,'drive_ok') for r in rows)),
        stop=next(('numerical'if n(r,'numerical')else 'overload'if n(r,'overload')else r['outcome']if r['outcome']!='strict'else 'screen'for r in rows if not n(r,'drive_ok')),'pass'))
    return ans

def paired(base,alt):
    delta=defaultdict(list)
    wins=losses=0
    for tag,x in base.items():
        y=alt[tag]
        assert all(y[k]==x[k]for k in ['case','unit','pose','load','shape','rep'])
        z=y['complete']-x['complete']
        delta[x['case']].append(z)
        wins+=int(z>0);losses+=int(z<0)
    assert len(delta)==22
    v=np.array([np.mean(delta[k])for k in sorted(delta)])
    rng=np.random.default_rng(120301)
    sample=rng.choice(v,(20000,len(v))).mean(1)*100
    return dict(wins=wins,losses=losses,change_pp=round(float(v.mean()*100),2),
                range95_pp=np.quantile(sample,[.025,.975]).round(2).tolist())
def summary(rows):
    a=list(rows)
    fields=list(a[0]);fields=fields[fields.index('first'):fields.index('stop')]
    return dict(sequences=len(a),**{k:sum(row[k] for row in a)for k in fields},causes=dict(Counter(r['stop'] for r in a)))
def group(rows):
    return {name:{r['tag']:r for r in rows if r['variant']==name}for name in NAMES}
def summarize(raw,repeats):
    groups=defaultdict(list)
    for row in raw:groups[row['variant'],row['tag']].append(row)
    rows=[train(a)for a in groups.values()]
    arms=group(rows)
    res={}
    for name,d in arms.items():
        assert len(d)==44*repeats and len({a['shape']for a in d.values()})==22
        assert all(c==2*repeats for c in Counter(a['case']for a in d.values()).values())
        runs=[r for r in raw if r['variant']==name]
        res[name]=dict(total=summary(d.values()),**{l:summary(r for r in d.values()if r['load']==l)for l in ('last2','pile')},
            clearance_min_mm={k:min(float(r[k])for r in runs)for k in ('seam','pad','wall','head')})
        if name!='long':res[name]['paired']=paired(arms['long'],d)
    return rows,res

if __name__=='__main__':
    first=[r for r in read(D.parent/'tipping_270101_1132/rollers_270101_1135.csv.gz')if r['variant']=='long']
    first+=read(D/'runs_270101_1201.csv.gz')
    rows,report=summarize(first,3)
    assert report['long']['total']['complete']==63
    print('Main:',{k:(v['total'],v.get('paired'))for k,v in report.items()})
    other=D/'substep_270101_1203.csv.gz'
    if other.exists()and 'Saved' in (D/'substep_270101_1203.log').read_text():
        fine=read(other)
        fine_rows,sensitivity=summarize(fine,1)
        for name,z in group(fine_rows).items():
            coarse={tag:r for tag,r in group(rows)[name].items()if int(r['rep'])==601}
            sensitivity[name]['fixed_coarse']=summary(coarse.values())
            sensitivity[name]['change_to_fine']=paired(coarse,z)
        write('sequences_270101_1205.csv',rows+fine_rows)
        results=dict(primary=report,substep=sensitivity,command_hashes_verified=len(first)+len(fine))
        (D/'comparison_270101_1205.json').open('x').write(json.dumps(results,indent=2))
        print('Fine:',{k:(v['total'],v['change_to_fine'])for k,v in sensitivity.items()})

"""Audit the exact matched controls and report turn and consecutive-start counts."""
from pathlib import Path
from datetime import datetime
from collections import Counter,defaultdict
import json,csv,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
DESIGNS=['still.free','rake.free','eccentric','staggered']

def load(folder):
    spec=json.loads(next(folder.glob('config*.json')).read_text())
    with next(folder.glob('cycles*.csv')).open() as stream:
        rows=list(csv.DictReader(stream))
    return spec,rows

def clean(r):return r['status']=='complete' and r['drops']=='1' and int(r['pinch_ms'])<10

def pair_ok(seq):return len(seq)==2 and all(map(clean,seq))

def floor(r):return int(r['at_top']) and float(r['lowest_z'])>37

def summary(g):
    seq=list(g.values())
    first=[s[0] for s in seq]
    rows=[r for s in seq for r in s]
    out=dict(starts=len(seq),first=sum(map(clean,first)),both=sum(map(pair_ok,seq)),
         turns=len(rows),clean=sum(map(clean,rows)),high=sum(map(floor,rows)),
         empty=sum(r['status']=='complete' and r['drops']=='0' for r in rows),
         stall=sum(r['status']=='stall' for r in rows),
         timeout=sum(r['status']=='timeout' for r in rows),
         park_failed=sum(r['status']=='off_center' for r in rows),
         pinch=sum(int(r['pinch_ms'])>=10 for r in rows),
         multiple=sum(int(r['drops'])>=2 for r in rows),
         one_exit=sum(int(r['drops'])==1 for r in rows),
         max_overlap=max(float(r['max_overlap_mm']) for r in rows),
         peak_opposed_N=max(float(r['peak_opposed_N']) for r in rows),
         pinch_source=dict(Counter(r['pinch_source'] for r in rows if int(r['pinch_ms'])>=10)))
    if 'cam_contact_ms' in first[0]:
        assert out['park_failed']==sum(int(r['park_failed']) for r in rows)
        assert all(float(r['cam_peak_Nmm'])<=.55 for r in rows)
        assert all((float(r['park_recess_mm'])>.2 and float(r['park_error_rad'])<=.04 and float(r['park_speed'])<=.6)
              for r in rows if int(r['at_top']) and not int(r['park_failed']))
        out.update(contact_turns=sum(int(r['cam_contact_ms'])>0 for r in rows),
            peak_cam_Nmm=max(float(r['cam_peak_Nmm']) for r in rows),
            peak_cam_N=max(float(r['cam_peak_N']) for r in rows),
            cam_overlap_mm=max(float(r['cam_overlap_mm']) for r in rows),
            backout=sum(int(r['backout']) for r in rows),
            saturated_turns=sum(float(r['saturated_ms'])>0 for r in rows),
            min_park_mm=min(float(r['park_recess_mm']) for r in rows if int(r['at_top']) and not int(r['park_failed'])))
    return out

def paired(control,test):
    result={}
    for label,f in [('first',lambda s:clean(s[0])),('both',pair_ok)]:
        labels={(False,True):'gained',(True,False):'lost',(True,True):'passed_both',(False,False):'failed_both'}
        ct=Counter(labels[f(control[k]),f(test[k])] for k in test)
        result[label]={k:ct[k] for k in labels.values()}
    return result

def main():
    path=Path(sys.argv[1])
    fresh,=(ROOT/'results').glob('fresh_*')
    old,base=load(fresh)
    spec=json.loads(next(path.glob('config*.json')).read_text())
    cache=next(path.glob('partial*.jsonl'))
    with cache.open() as stream:
        checkpoint=[{k:'' if v is None else str(v) for k,v in r.items()}
                    for line in stream if line.endswith('\n') for r in json.loads(line)]
    if len(sys.argv)>2:
        spec['seeds']=[s for s in spec['seeds'] if s<=int(sys.argv[2])]
        print('Partial check',spec['seeds'])
        rows=checkpoint
    else:
        _,rows=load(path)
        assert rows==checkpoint,'CSV does not match per-start checkpoints'
    assert old['engine']==spec['engine'] and old['pack_step']==spec['pack_step'] and old['pack_mu']==spec['pack_mu']
    profiles=sorted({c['pill'] for c in spec['configs']})
    keys={(p,s) for p in profiles for s in spec['seeds']}
    for c in spec['configs']:
        ref,=[d for d in old['configs'] if d['pill']==c['pill'] and d['name']=='still.free']
        assert all(c[k]==v for k,v in ref.items() if k!='name')
    by=defaultdict(lambda:defaultdict(list))
    for r in base+rows:
        k=r['pill'],int(r['seed'])
        if r['design'] in DESIGNS and int(r['turn'])<=2 and k in keys:
            assert not r['warnings'] and int(r['batch_limit_samples'])==0
            assert len(json.loads(r['chute_txyz']))==int(r['drops'])
            assert int(r['turn'])==len(by[r['design']][k])+1
            assert r['status'] in ('complete','stall','timeout','off_center')
            by[r['design']][k].append(r)
    assert set(by)==set(DESIGNS)
    ref=by['still.free']
    stats={}
    for d in DESIGNS:
        g=by[d]
        assert set(g)==keys
        assert all(len(s)==2 or s[0]['status']!='complete' for s in g.values())
        assert all(ref[k][0]['start_signature']==s[0]['start_signature'] for k,s in g.items())
        st=summary(g)
        st['initial_checkpoint_matches']=sum(ref[k][0]['pause_signature']==s[0]['pause_signature'] for k,s in g.items())
        st['paired']=paired(ref,g)
        high=[k for k in g if floor(ref[k][0])]
        st['control_high_first']=len(high)
        st['rescued_from_high']=sum(clean(g[k][0]) for k in high)
        st['first_high']=sum(floor(g[k][0]) for k in g)
        if d in ('eccentric','staggered'):
            st['backout_reached_park']=sum(int(r['backout']) and not int(r['park_failed']) for seq in g.values() for r in seq)
            st['cam_opposed_proxy']=sum(int(r['pinch_ms'])>=10 and 'agitator' in r['pinch_source'] for seq in g.values() for r in seq)
        st['profiles']={}
        for p in profiles:
            seq=[g[k] for k in keys if k[0]==p]
            st['profiles'][p]=dict(first=sum(clean(s[0]) for s in seq),both=sum(map(pair_ok,seq)))
        stats[d]=st
        print(d,{k:v for k,v in st.items() if k!='profiles'})
    if len(sys.argv)>2:return
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    dest=path/f'audit_{stamp}.json'
    with dest.open('x') as h:json.dump(dict(fresh=fresh.name,archive=path.name,counts=stats),h,indent=2)
    print(dest)
if __name__=='__main__':main()

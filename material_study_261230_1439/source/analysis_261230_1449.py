"""Verify the crossed design before summarizing. Unfinished sequences remain failures."""
from score_261230_1442 import *
from extend_261230_1445 import HOLD,SCREEN,NEW,BASE,DATA,asdict,Setting,choices,finalists,CASES,ZONES,setting,combos,Mix
from facing_261230_1450 import faces
from placement_261230_1447 import local_cases
from sensitivity_261230_1446 import refine,levels,SUBSET

def audit_archived():
    def key(r):return (r['seed'],r['pill'],float(r['us']),r['turn'])
    with (ROOT/'input'/'confirmation_261230_1114.csv').open() as f:
        archived={key(r):r for r in csv.DictReader(f) if r['design']==BASE}
    fresh=[r for t in ('screen','compare','control') for r in load(t) if r['case'] in ('base','reference','control')]
    for row in fresh:
        original=archived[key(row)]
        bad=[k for k in original if k!='case' and original[k]!=row[k]]
        assert not bad,(key(row),bad)
    return len(fresh),len(set(map(key,fresh)))

def matrix():
    arms={'base':Setting()}
    for name,law in CASES.items():
        for where,z in ZONES.items():arms[name+'_'+where]=setting(z,law)
    return dict(screen=(SCREEN,arms,[25],2),
        combos=(SCREEN,{k:v for k,v in combos().items() if not isinstance(v,Mix)},[25],2),
        hybrid=(SCREEN,{k:v for k,v in combos().items() if isinstance(v,Mix)},[25],2),
        compare=(HOLD,choices(),[25,12.5],2),placement=(HOLD,local_cases(),[12.5],2),
        friction=(SUBSET,levels(),[12.5],2),refine=(SUBSET[:48],refine(),[5],2),
        faces=(SUBSET[:48],faces(),[25,5],2),extended=(NEW,finalists(),[12.5],5))
def checked(tag,spec):
    packs,group,times,n=spec
    starts={p['signature']:(p['seed'],p['pill'],len(p['q'])) for p in packs}
    assert len(starts)==len(packs)
    expected={(sig,name,us) for sig in starts for name in group for us in times}
    out=[]
    for key,rs in grouped(load(tag),'signature','case','us').items():
        sig,name,u=key
        expected.remove((sig,name,float(u)))
        law=group[name]
        s=sequence(tag,rs)
        assert (s['seed'],s['pill'],s['stock'])==starts[sig] and s['cycles']==n and s['design']==BASE
        assert all(r['status'] in ('complete','stall','timeout') and r['turn']==str(i) for i,r in enumerate(rs,1))
        assert all(int(r['drops'])<=1 and (int(r['exited'])>=0)==(r['drops']=='1') for r in rs), 'Extend identity checks for multi-exits'
        for field,value in asdict(law).items():
            if field in ('us','cycles'):continue
            for r in rs:assert (r[field] if isinstance(value,str) else float(r[field]))==value,(tag,key,field)
        s.update({k:rs[0].get(k,'') for k in ('second','e2','mu2','k2','rr2')})
        s['timeout']=s['stop']-s['stall']
        s['cleared2']=int(len(rs)>=2 and all(int(r['clean']) for r in rs[:2]))
        empty=[r['drops']=='0' and r['status']=='complete' for r in rs]
        s['empty_run']=int(s['miss']==n)
        s['first_empty']=int(empty[0])
        s['repeat_empty']=int(any(a and b for a,b in zip(empty,empty[1:])))
        s['delivered']=sum(int(r['drops']) for r in rs)
        s['clean_before_failure']=next((j for j,r in enumerate(rs) if not int(r['clean'])),len(rs))
        s['warning_or_stop']=int(s['stop'] or s['flag'])
        out.append(s)
    assert not expected,(tag,len(expected))
    return out
def table(seq,fields='batch us case'):
    output=[]
    for key,rs in grouped(seq,*fields.split()).items():
        vals=totals(rs)
        vals.pop('empty_pair')
        vals.update({k:sum(r[k] for r in rs) for k in ['timeout','cleared2','empty_run','first_empty','repeat_empty','delivered','clean_before_failure','warning_or_stop']})
        output.append(dict(zip(fields.split(),key),**vals))
    return output
def summarize_hits():
    file,=(ROOT/'validation').glob('bounce_2*.csv')
    with file.open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==576
    by=grouped(rows,'signature')
    assert set(k[0] for k in by)==set(p['signature'] for p in HOLD)
    for vals in by.values():
        assert len(vals)==4 and len({r['case'] for r in vals})==4
        assert all(len({r[f] for r in vals})==1 for f in ['particle','zone','t_s','incoming_mm_s','initial_gap_mm'])
    out=[]
    for z in ('any','8','7','6'):
        g=[x for x in rows if x['t_s'] and (z=='any' or z==x['zone'])]
        for period in (2,4,8):
            def gap(name):
                return np.array([float(r[f'lift{period}_mm']) for r in sorted(select(g,case=name),key=lambda x:x['signature'])])
            ref=gap('reference')
            for name, in grouped(g,'case'):
                a=gap(name)
                out.append(dict(case=name,zone=z,ms=period,hits=len(a),q25_mm=np.percentile(a,25),median_mm=np.median(a),
                    q75_mm=np.percentile(a,75),over_1mm=int((a>1).sum()),less_than_reference=int((a<ref).sum()),tied=int((a==ref).sum())))
    return out
def differences(a):
    out=[]
    for (tag,u,name),g in grouped(a,'batch','us','case').items():
        if tag in ('screen','hybrid','combos') or name=='reference':continue
        src='compare' if tag in ('placement','friction') else tag
        if tag=='faces':src='refine' if u==5 else 'compare'
        sigs=set(r['signature'] for r in g)
        ctrl=[s for s in select(a,batch=src,us=u,case='reference') if s['signature'] in sigs]
        for field in ('passed','stall','stop','dry','flag','ordered','cleared2','repeat_empty','first_empty','warning_or_stop'):
            out.append(dict(batch=tag,us=u,case=name,reference=src,**paired(ctrl,g,field)))
    return out
def sweeps(a):
    rows=[]
    subset=set(p['signature'] for p in SUBSET)
    for s in a:
        if s['us']!=12.5 or s['signature'] not in subset:continue
        if s['batch']=='friction' or s['batch']=='compare' and s['case'] in ['drum_smooth','drum_mild','reference']:
            rows.append(dict(s,e=s['pad_e'] if s['zones'] else .65,mu=s['pad_mu'] if s['zones'] else .30))
    out=sorted(table(rows,'e mu case'),key=lambda r:(r['e'],r['mu']))
    assert len(out)==11 and all(s['starts']==72 for s in out)
    return out
def resolution(a):
    sigs=set(p['signature'] for p in SUBSET[:48])
    g=[s for s in a if s['signature'] in sigs and s['batch'] in ['compare','refine'] and s['case'] in refine()]
    g.extend(s for s in a if s['signature'] in sigs and s['batch'] in ['placement','faces'] and s['case'] in faces())
    out=table(g,'us case')
    for s in out:
        x=select(g,case=s['case'],us=5)
        y=select(g,case=s['case'],us=s['us'])
        p=paired(x,y,'passed')
        s['changed_vs_finest']=p['up']+p['down']
    return out
def main():
    stamp0=stamp()
    (ROOT/'analysis').mkdir(exist_ok=True)
    raw=[v for k,spec in matrix().items() for v in checked(k,spec)]
    print('Archive control rows and unique replays',audit_archived())
    print('Non-control batch starts and commands',len(raw),sum(r['turns'] for r in raw))
    files=dict(runs=raw,summary=table(raw),profiles=table(raw,'batch us case pill'),contrasts=differences(raw),
       sweep=sweeps(raw),resolution=resolution(raw),impacts=summarize_hits())
    files['head_to_head']=[dict(baseline='all_smooth',candidate='low23',batch='extended',
        **paired(select(raw,batch='extended',case='all_smooth'),select(raw,batch='extended',case='low23'),m))
        for m in ('passed','stall','dry','repeat_empty')]
    for k,v in files.items():dump(f'{k}_{stamp0}.csv',v)
    print('Saved',stamp0)
if __name__=='__main__':main()

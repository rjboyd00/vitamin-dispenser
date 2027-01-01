"""Generate denominators, paired changes, numerical diagnostics, and an audit trail."""
from checks_261230_0030 import *
from pathlib import Path
BATCH=['screen','spacing','compare','matches','confirm','ramps','rampcheck']
MAIN='compare+matches'
WAYS=['direct','shelf','track','ledge','relief']
MODES=['fixed','zero','Y','Z','YZ']

def write(folder,name,rows,t):
    a=list(rows)
    with (folder/f'{name}_{t}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(a[0]))
        writer.writeheader();writer.writerows(a)
def join(registry):
    keys=sorted({k for t in ('compare','matches') for p,k,i in registry.by[t]})
    for subset in ('all','long','short','oil'):
        for key in keys:
            ss=registry.seq(MAIN,key,subset)
            yield dict(subset=subset,design=key,**metrics(list(ss.values())))

def comparisons(r):
    for k in ('left','right'):
        yield from r.contrast('compare+ramps','track.cradle.fixed',k,'long')
    sel,={k for p,k,i in r.by['rampcheck'] if k!='original'}
    yield from r.contrast('rampcheck','original',sel,'long')
    for subset in ('all','long','oil'):
        for w in WAYS:
            if w!='track':
                yield from r.contrast(MAIN,w+'.cradle.fixed','track.cradle.fixed',subset)
        for w in ('shelf','direct','track'):
            yield from r.contrast(MAIN,w+'.standard.fixed',w+'.cradle.fixed',subset)
        for w in ('shelf','track'):
            base=w+'.cradle.'
            for m in MODES[1:]:
                yield from r.contrast(MAIN,base+'fixed',base+m,subset)
                if m!='zero':
                    yield from r.contrast(MAIN,base+'zero',base+m,subset)
    for x,y in [('nominal','revised'),('nominal','nominal_wide'),('revised','revised_wide'),
                ('nominal','fine_fixed'),('combined','fine_YZ'),('nominal','combined'),('fine_fixed','fine_YZ')]:
        yield from r.contrast('confirm',x,y)

def profile_table(r):
    rows={}
    for (tag,p,k),c in r.setup.items():
        row=dict(pill=p,label=c['label'],type=c['shape'],length_mm=c['length'],diameter_mm=c['diameter'],
            mass_g=c['mass'],drum=c['drum'],pocket_span_mm=c['span'],floor_before_bevel_mm=2*c['r'],
            depth_mm=round(22-c['seat'],3),guide_gap_mm=c['lane'])
        assert rows.setdefault(p,row)==row
    for p in sorted(rows):
        yield dict(**rows[p],studies=' '.join(t for t in r.by if any(u==p for u,k,i in r.by[t])))

def positions(r):
    # Diagnostic per completed or stopped command. Each condition retains all its own attempted turns.
    for tag in [MAIN,'ramps','rampcheck']:
        names=['direct.cradle.fixed','track.cradle.fixed','shelf.cradle.fixed','track.cradle.YZ'] if tag==MAIN else sorted({k for p,k,i in r.by[tag]})
        for key in names:
            groups=r.seq(tag,key,'long')
            vals=metrics(list(groups.values()))
            empty=[float(t['lowest_z']) for seq in groups.values() for t in seq if t['drops']=='0' and t['status']=='complete']
            yield dict(study=tag,design=key,empty_over_37=sum(z>37 for z in empty),min_empty=min(empty,default=''),max_empty=max(empty,default=''),**vals)

def make():
    r=Registry(BATCH)
    assert len(r.by['compare'])==576 and len(r.by['matches'])==192
    assert len(r.by['screen'])==360 and len(r.by['spacing'])==180
    assert len(r.by['confirm'])==140
    assert len(r.starts)==142
    assert len(r.by['ramps'])==60 and len(r.by['rampcheck'])==60
    assert set(r.seq(MAIN,'track.cradle.fixed','long'))==set(r.seq('ramps','left'))==set(r.seq('ramps','right'))
    reference=set(r.seq(MAIN,'track.cradle.fixed'))
    for k in {k for t in ('compare','matches') for p,k,i in r.by[t]}:
        assert set(r.seq(MAIN,k))==reference
    for tag in ('compare','confirm'):
        sets=group(list(r.by[tag]),lambda q:(q[0],q[2]))
        for pile,g in sets.items():
            if tag=='compare':
                for w in ['track','shelf']:
                    states=[r.by[tag][k][0]['pause_signature'] for k in g if k[1].startswith(w+'.cradle.')]
                    assert len(states)==5 and len(set(states))==1
            else:
                for names in [('nominal','combined'),('fine_fixed','fine_YZ')]:
                    assert len({r.by[tag][k][0]['pause_signature'] for k in g if k[1] in names})==1
    return r
if __name__=='__main__':
    r=make()
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    f=ROOT/f'tables_{stamp}';f.mkdir()
    for name,items in [('batches',r.totals),('diagnostics',r.diagnostics),('outcomes',r.summarize()),('main',join(r)),
                       ('paired',comparisons(r)),('profiles',profile_table(r)),('ramps',positions(r))]:
        write(f,name,items,stamp)
    print(f,len(r.starts),'different fills',len(r.shapes),'profiles',sum(t['all_n'] for t in r.totals),'turns')

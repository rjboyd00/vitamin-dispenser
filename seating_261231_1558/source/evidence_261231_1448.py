"""Read-only analysis of the original drive and spacing tests. Never starts a solver."""
from compare_261231_1437 import *
from pitchfilm_261231_1439 import N8
from pathlib import Path
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
import argparse, csv

OUT=ROOT/'analysis'
LEDGER=ROOT/'diagnosis'/'ledger_261231_1438.csv'
DISPLAY={SLIM:'Original',PHASE[1]:'Opposed wings only',PHASE[2]:'Opposed stairs only',
         PHASE[3]:'Both opposed, aligned',START:'Half pitch, standard pulse',
         SIDE:'Side shelf',NARROW:'Tapered V',WIDE:'No shelf, circular',
         WALK:'Half pitch, 33°',TUNE_ORIGINAL[3]:'Sync, one cycle, trigger 1'}
def display(name):
    if name in DISPLAY:return DISPLAY[name]
    c=cases[name];p=settings[name]
    timing='opposed' if p.stairs and p.wings else 'sync' if not p.stairs and not p.wings else 'one opposed'
    return f'{c.teeth} teeth, {100*c.stagger:g}%, {c.delay-1000}°, {timing}, {p.cycles} cycles, {p.gain}%, trigger {p.trigger}'
def read(path):
    with path.open()as f:return list(csv.DictReader(f))
def identity(x):return int(x['seed']),x['pill']
def index(rows):return {identity(r):r for r in rows}
def write(path,rows):
    assert rows
    with path.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def failures(group):
    failures=[]
    if float(group[0]['startup_ms'])>=10:failures.append('startup')
    for r in group:
        issues=[]
        if r['status']!='complete':issues.append(r['status'])
        elif int(r['drops'])==0:issues.append('empty')
        elif int(r['drops'])>1:issues.append('multiple')
        if float(r['feed_ms'])>=10:issues.append('feeder')
        if float(r['pinch_ms'])>=10:issues.append('drum')
        if int(r['pending']):issues.append('pending')
        if issues:failures.append(r['turn']+' '+'+'.join(issues))
    return ' | '.join(failures)

@dataclass
class Batch:
    names: list
    packs: list
    us: float=12.5
    law: str=OFF
    cycles: int=8

def plan():
    pick=chosen()
    arms=list(dict.fromkeys([SLIM,pick,PHASE[-1],SIDE]))
    assert {p['seed']for p in HOLD[:12]}=={155601,155602}
    assert len({p['signature'] for p in HOLD+EXTRA+VALID})==168
    DISPLAY.update({pick:'Selected half pitch',N8[0]:'Eight teeth, aligned',N8[1]:'Eight teeth, 25%',
                    N8[2]:'Eight teeth, 50%',N8[3]:'Eight teeth, 75%'})
    return pick,dict(
        phase=Batch(PHASE,VALID),tooth=Batch(EXPERIMENTS,SAMPLE,25),offset=Batch(PITCHES,SAMPLE,25),
        pulse=Batch(TUNE_ORIGINAL+TUNE_STAGGER,SAMPLE,25),rerank=Batch(shortlist(),VALID),
        isolated=Batch(TIMINGS+OTHERS,ISOLATED,cycles=1),spacing=Batch(N8,EXTRA),
        fresh=Batch(nominees(),HOLD),micro=Batch(arms,HOLD[:12],5),soft=Batch(arms,HOLD[:12],law=ALT),
        separate=Batch([SLIM],VALID+HOLD))

@lru_cache(None)
def read_complete(tag):
    return records(tag)
def check_batch(tag,b):
    paths=list((ROOT/'results').glob(tag+'_2*.csv'))
    if not paths:return 'not started'
    assert len(paths)==1,paths
    rows=read_complete(tag)
    if not rows:return 'no saved commands'
    if any(None in r.values()for r in rows):return 'incomplete trailing row'
    groups=group(rows,'design','signature')
    pairs={(a,p['signature']):p for a in b.names for p in b.packs}
    assert len(pairs)==len(b.names)*len(b.packs)
    extra=groups.keys()-pairs.keys()
    assert not extra,(tag,'unexpected design or starting array',len(extra))
    if len(groups)<len(pairs):return f'{len(groups)}/{len(pairs)} starts present'
    stats=defaultdict(dict)
    for (name,sig),seq in groups.items():
        if len(seq)<b.cycles and seq[-1]['status']=='complete':return 'incomplete command sequence'
        p=pairs[name,sig]
        seen=[]
        for t in seq:
            assert t['case']==b.law and float(t['us'])==b.us and int(t['cycles'])==b.cycles
            assert identity(t)==identity(p) and int(t['stock'])==len(p['q'])
            expected=t['status']=='complete' and int(t['drops'])==1 and not int(t['pending']) and max(float(t[k])for k in ('startup_ms','feed_ms','pinch_ms'))<10
            assert expected==bool(int(t['clean'])),(name,identity(t),t['turn'])
            if int(t['drops'])==1:seen.append(int(t['exited']))
        assert len(set(seen))==len(seen) and -1 not in seen
        a=evaluate(seq)
        a.update(startup=int(float(seq[0]['startup_ms'])>=10),
                 pressure_turns=sum(max(float(t['feed_ms']),float(t['pinch_ms']))>=10 for t in seq),
                 bad=failures(seq),not_seated=sum(t['seat']=='-1'for t in seq),
                 seat_mismatch=int(any(t['seat']!=t['exited'] and t['drops']=='1'for t in seq)))
        assert bool(a['passed'])== (not a['bad'])
        stats[name][identity(p)]=a
    assert all(len(stats[n])==len(b.packs)for n in b.names)
    return {n:list(stats[n].values())for n in b.names}

def totals(tag,name,runs):
    s=summaryflow(runs)[0]
    cfg=cases[name]
    shelf=STAGES.get(name)
    ctrl=settings.get(name)
    return dict(study=tag,design=name,label=display(name),step_us=runs[0]['us'],surface=runs[0]['case'],
        frequency_Hz=cfg.hz,teeth=cfg.teeth,offset_fraction=cfg.stagger,offset_mm=round(45.425/cfg.teeth*cfg.stagger,5),
        stair_phase_deg=180 if cfg.phase==-1 else 0,vertical_phase_deg=cfg.delay-1000 if cfg.delay>=1000 else 0,
        wing_phase_deg=(180 if ctrl and ctrl.wings else 0)if shelf and shelf.form=='vee' else '',
        pulse_gain=cfg.lift,trigger=-cfg.push if cfg.push else '',pulse_cycles=2 if not ctrl and cfg.push else ctrl.cycles if ctrl else '',
        initial_min=min(q['stock']for q in runs),initial_max=max(q['stock']for q in runs),
        starts=len(runs),commands_per_start=runs[0]['cycles'],**{k:s[k]for k in
        'raw passed strict metered clean turns untried exit miss multi stop press feed pinch over topped worst peak'.split()},
        **{k:sum(q[k]for q in runs)for k in ('dry','startup','pressure_turns','pending','seat_mismatch')})
def start_rows(groups):
    for tag,arms in groups.items():
        for name,rows in arms.items():
            for r in rows:
                yield dict(study=tag,label=display(name),**{k:r[k]for k in
                    'design seed pill signature us case cycles stock turns untried passed strict raw clean exit miss stop press pinch feed startup pressure_turns multi pending seat_mismatch over maxmm peak_on bad'.split()})

def pairs(tag,left,right,reference='Original',label=None,ci=False):
    assert left and right
    c,d=index(left),index(right)
    assert len(left)==len(c)==len(right)==len(d) and c.keys()==d.keys()
    assert all(c[k]['signature']==d[k]['signature'] for k in c)
    for field in ['passed','raw','strict','press','stop','dry','over','metered']:
        left_n=sum(a[field]for a in left);right_n=sum(a[field]for a in right)
        up=sum(d[k][field]>c[k][field]for k in c)
        down=sum(d[k][field]<c[k][field]for k in c)
        assert up-down==right_n-left_n
        pp=round(100*(up-down)/len(left),3)
        interval={'low':'','high':''}
        if ci:
            assert sorted(Counter(k[0]for k in c).values())==[6]*(len(left)//6)
            interval=paired(left,right,field)
            assert interval['up']==up and interval['down']==down and interval['pp']==pp
        yield dict(study=tag,reference=reference,arm=label or display(right[0]['design']),
             original_design=left[0]['design'],new_design=right[0]['design'],metric=field,starts=len(c),
             original_count=left_n,new_count=right_n,gained=up,lost=down,both_yes=left_n-down,
             both_no=len(c)-left_n-up,difference_pp=pp,low95_pp=interval['low'],high95_pp=interval['high'])

def history(groups,pick):
    ledger={(int(r['seed']),r['profile']):r for r in read(LEDGER)}
    old=index(groups['phase'][SLIM])
    assert [k for k,s in old.items()if s['stock']!=16]==[(155508,'BE1')] and old[155508,'BE1']['stock']==15
    archived={(s['signature'],s['turn']):s for s in read_complete('phase')if s['design']==SLIM}
    replays=read(LEDGER.parent/'replay_261231_1432.csv')
    assert len(replays)==215 and {identity(r)for r in replays}==set(ledger)
    for replay in replays:
        saved=archived[replay['signature'],replay['turn']]
        assert len(saved)==int(replay['verified_fields']) and all(saved[k]==v for k,v in replay.items()if k!='verified_fields')
    assert len(ledger)==28 and set(ledger)=={k for k,r in old.items()if not r['passed']}
    new={**groups['phase'],**groups['rerank']}
    assert len(new)==8
    for arm,rows in new.items():
        if arm==SLIM:continue
        for k,b in sorted(index(rows).items()):
            a=old[k]
            assert a['signature']==b['signature']
            t=ledger.get(k,{})
            if t:
                assert int(t['observed_commands'])==a['turns'] and int(t['exits'])==a['exit']
                assert int(t['clean_commands'])==a['clean']
            yield dict(profile=k[1],seed=k[0],candidate=display(arm),design=arm,selected=int(arm==pick),
                  old_group=t.get('group','Passed'),old_modes=t.get('contributing_modes',''),old_bad_turns=t.get('failed_turns',''),
                  old_pass=a['passed'],new_pass=b['passed'],change=('kept pass' if a['passed']else 'recovered')if b['passed']else ('lost pass' if a['passed']else 'both failed'),
                  new_issues=b['bad'],old_clean=a['clean'],new_clean=b['clean'],signature=a['signature'])

def groupcheck(groups):
    if 'separate'not in groups or 'fresh'not in groups:return []
    targets=[(tag,r)for tag in ('phase','fresh')for r in read_complete(tag)if r['design']==SLIM]
    old={(r['signature'],r['turn']):(tag,r)for tag,r in targets}
    new=read_complete('separate')
    assert len(new)==len(old)==len(targets)
    output=[]
    for v in new:
        tag,w=old[v['signature'],v['turn']]
        diff={k for k in w if w[k]!=v[k]}
        assert diff<={'feed_peak_N','feed_ms','startup_ms','pinch_ms','peak_opposed_N','clean','ordered'}
        output.append(dict(study=tag,profile=w['pill'],seed=w['seed'],turn=w['turn'],changed_fields=' '.join(sorted(diff)),
          **{c+'_'+k:t[k]for c,t in [('same',w),('split',v)]for k in ('feed_peak_N','feed_ms','startup_ms','pinch_ms','peak_opposed_N','clean')}))
    return output

def contrasts(groups,pick):
    base=groups['phase'][SLIM]
    for tag in ('phase','rerank'):
        for name,seq in groups[tag].items():
            if name!=SLIM:yield from pairs(tag,base,seq)
    for tag,ref in [('tooth',SLIM),('offset',PITCHES[4]),('pulse',SLIM),('isolated',SLIM)]:
        for name,seq in groups[tag].items():
            if name!=ref:yield from pairs(tag,groups[tag][ref],seq,display(ref))
    if 'spacing'in groups:
        for name in N8[1:]:
            yield from pairs('spacing',groups['spacing'][N8[0]],groups['spacing'][name],display(N8[0]),ci=True)
    if 'fresh'not in groups:return
    f=groups['fresh']
    for name,seq in f.items():
        if name!=SLIM:yield from pairs('fresh',f[SLIM],seq,ci=True)
    yield from pairs('stagger only',f[PHASE[-1]],f[START],display(PHASE[-1]),ci=True)
    yield from pairs('pulse only',f[START],f[pick],display(START),ci=True)
    for tag in ('micro','soft'):
        if tag not in groups:continue
        panel=groups[tag]
        for name,seq in panel.items():
            earlier=index(seq)
            reference=[s for s in f[name]if identity(s)in earlier]
            yield from pairs(tag+' vs nominal',reference,seq,display(name)+' nominal')
        yield from pairs(tag+' vs original',panel[SLIM],panel[pick])
    if 'separate'in groups:
        for tag in ('phase','fresh'):
            ref=groups[tag][SLIM];keyset=index(ref)
            split=[s for s in groups['separate'][SLIM]if identity(s)in keyset]
            yield from pairs(tag+' grouping',ref,split,label='Separate force groups')
            if tag=='fresh':yield from pairs('fresh vs split',split,f[pick],'Separate force groups',ci=True)

def profile_table(groups,pick):
    rows=[]
    if 'fresh'in groups:
        for profile in sorted({x['pill']for x in groups['fresh'][SLIM]}):
            a,b=[[x for x in groups['fresh'][name]if x['pill']==profile]for name in [SLIM,pick]]
            assert len(a)==len(b)==12
            t=next(pairs('profile',a,b))
            rows.append(dict(profile=profile,starts=len(a),original=t['original_count'],selected=t['new_count'],
                             recovered=t['gained'],lost=t['lost'],original_press=sum(s['press']for s in a),selected_press=sum(s['press']for s in b)))
    return rows

def difference(row):
    d=row['difference_pp'];l=row['low95_pp'];h=row['high95_pp']
    return f"{d:+.1f} ({l:+.1f} to {h:+.1f})" if l!='' else f'{d:+.1f}'
def table(head,rows):
    lines=[head,['---']+['---:']*(len(head)-1)]+list(rows)
    assert all(len(a)==len(head)for a in lines)
    return '\n'.join('| '+' | '.join(map(str,a))+' |' for a in lines)
def make_report(pick,groups,files,tables,provisional):
    counts={(a['study'],a['design']):a for a in tables['cohorts']}
    paired_rows={(a['study'],a['new_design'],a['metric']):a for a in tables['paired']}
    def p(tag,name,metric='passed'):return paired_rows[tag,name,metric]
    def n(tag,name):return counts[tag,name]
    def ref(label,kind):return f'[{label}]({files[kind].name})'
    messages=[]
    add=messages.append
    add('# What changed when the stairs and wings moved independently?')
    if provisional:add('**Interim check.** Incomplete studies are omitted.')
    if 'fresh'in groups:
        r=p('fresh',pick)
        add(f"**The selected design passed {r['new_count']} of 72 previously unseen fills. The original passed {r['original_count']}.** On the same starts, {r['gained']} previous failures became passes and {r['lost']} previous passes became failures. The difference was {difference(r)} percentage points, with the 95% interval in parentheses.")
        if r['low95_pp']<=0<=r['high95_pp']:add('The interval includes zero. These starts leave the direction of the effect uncertain.')
        add('The original used aligned, synchronized stairs and V wings. The selected design alternated both pairs by 180°, staggered the right teeth backward by 4.54 mm, and pulsed the V at full gain when one or fewer capsules were on the stairs. The original trigger was two or fewer at 80% gain. Both used five tooth periods, an 18 Hz drive, a 115° phase setting, and two-cycle pulses. No separate shaker was applied.')
        add('## Fresh comparison')
        def values(name):
            t=n('fresh',name)
            return [t['label'],t['raw'],t['passed'],t['strict'],t['press'],t['stop'],t['over'],t['dry'],t['worst']]
        order=list(dict.fromkeys([SLIM,pick,*groups['fresh']]))
        add(table(['Design','8 singles','Clean','Strict','Warning','Stopped','Overlap','Empty','Peak on stairs'],[values(a)for a in order]))
        add('Each count is out of 72 fills, except the highest sampled stair inventory in the last column. Eight singles means exactly one exit on each command. Clean also requires no pending exit or sustained opposing load during startup or any command. Strict adds full seating of each released capsule at closure and modeled overlap no greater than 0.25 mm. Warning, stopped, excess overlap, and completed empty columns can overlap.')
        original=n('fresh',SLIM);selected=n('fresh',pick);wide=n('fresh',WIDE)
        add(f"The selected arm completed {selected['clean']} clean commands out of {selected['turns']} attempted, against {original['clean']} of {original['turns']} for the original. A stop cancels the remaining commands. No fresh design produced multiple or pending exits in the recorded commands.")
        add(f"The 14 Hz circular control without a shelf had the most clean fills ({wide['passed']}) and no stops. In {wide['topped']} fills it carried more than seven capsules on the stairs. None of its clean fills also stayed within seven. The selected arm achieved both goals on {selected['metered']} fills. The unshelved control also changes tooth rise, frequency, and orbit, so this comparison cannot isolate the shelf's contribution.")
        a=p('stagger only',START);b=p('pulse only',pick)
        add(f"At fixed opposing motion and standard pulse, adding half-pitch stagger changed clean fills from {a['original_count']} to {a['new_count']}. The paired difference was {difference(a)} percentage points. At that stagger, changing the trigger and gain together changed clean fills from {b['original_count']} to {b['new_count']} with a difference of {difference(b)} percentage points. The primary comparison combines several changes.")
        add(f"{ref('Results by capsule profile','profiles')} · {ref('All paired differences','paired')} · {ref('One row per simulated fill or release','starts')}")
    add('## What happened to the 28 old failures?')
    add('The tooth, spatial offset, and pulse screens each reused the same six historical starts. Historical reranking reused these and the other 42 old starts. The results below describe the same 48 fills used in development. BE1 seed 155508 started with 15 capsules. The other 47, including every original failed fill, started with 16.')
    def old_line(tag,name):
        t=n(tag,name);a=p(tag,name) if name!=SLIM else None
        return [display(name),t['passed'],a['gained'] if a else '–',a['lost']if a else '–',t['strict'],t['press'],t['stop']]
    add(table(['Design','Clean','Recovered','Lost','Strict','Warning','Stopped'],
       [old_line(tag,name)for tag in ('phase','rerank')for name in groups[tag]]))
    prior=[r for r in tables['historical']if r['selected']]
    grouped=group(prior,'old_group')
    def restored(k):
        rows=grouped[k,]
        return f"{sum(q['new_pass']for q in rows)}/{len(rows)}"
    reasons=[('Feeder warning','warning-only'),('Shelf bridge','shelf-bridge-only'),('Unseated tip','unseated-tip-only'),('Drum stall','stall-only'),('Late arrival','late-only')]
    counts_text=', '.join(f'{restored(k)} {v}' for k,v in reasons)
    add(f"The selected design recovered {counts_text}, and {restored('Mixed')} mixed failures. Recovery requires all eight commands to pass. The 28 original failures and 20 original passes are the denominators for recovered and lost fills, respectively.")
    mixed=sorted(grouped['Mixed',],key=lambda r:r['seed'])
    add(table(['Original mixed case','Original issues','Selected outcome'],[(f"{q['profile']} {q['seed']}",q['old_modes'],q['new_issues'].replace('|',',') or 'Passed')for q in mixed]))
    lost=[a for a in prior if a['change']=='lost pass']
    add(f"BK1 accounted for four of the {len(lost)} newly failed historical starts. A recovered fill does not establish that the same capsule changed course. {ref('Matched gains, losses, and failure details by identity','historical')} · [Original ledger](../diagnosis/ledger_261231_1438.csv)")
    if 'spacing'in groups:
        add('## Eight-tooth spacing on 48 other starts')
        def space_line(name):
            a=n('spacing',name)
            delta=p('spacing',name)if name!=N8[0]else None
            return [display(name),a['passed'],a['strict'],a['press'],a['stop'],difference(delta) if delta else 'Reference']
        add(table(['Pattern','Clean','Strict','Warning','Stopped','Difference vs aligned, points'],[space_line(a)for a in N8]))
        add('The spacing check used eight new seeds and fixed the nominal tooth pitch at 5.68 mm. All four patterns used the 80% pulse triggered at two or fewer capsules. The 25% pattern recovered 16 aligned failures and lost five aligned passes. The right row is shifted and then clipped to the runway. Quarter, half, and three-quarter offsets also raise the last right edge by 2.025, 1.350, and 0.675 mm relative to aligned teeth. The difference applies to each complete pattern.')
    add('## Checks that affect interpretation')
    if 'micro'in groups and 'soft'in groups and 'fresh'in groups:
        def check_line(name):
            a=p('micro vs nominal',name);b=p('soft vs nominal',name)
            assert a['original_count']==b['original_count']
            return [display(name),a['original_count'],a['new_count'],f"{a['gained']} / {a['lost']}",b['new_count'],f"{b['gained']} / {b['lost']}"]
        add(table(['Same 12 fresh starts','Nominal','Finer step','Gain / loss','Other surface','Gain / loss'], [check_line(a)for a in groups['micro']]))
        add('Only the first two fresh seed groups were tested again. The finer step was 5 µs instead of 12.5 µs. The other surface used the nominal step and changed friction from 0.23 to 0.25 while halving normal stiffness. Each gain and loss is relative to that same design at nominal settings.')
    if tables['pressure']:
        changed=Counter(t['study']for t in tables['pressure']if t['changed_fields'])
        flags=Counter(t['study']for t in tables['pressure']if t['same_clean']!=t['split_clean'])
        c=p('phase grouping',SLIM);f=p('fresh grouping',SLIM)
        assert not sum(flags.values()) and c['original_count']==c['new_count'] and f['original_count']==f['new_count']
        assert len(tables['pressure'])==920
        add(f"The solver normally pools both synchronous wings when scoring forces. Counting them separately changed reported load fields on {changed['phase']} historical and {changed['fresh']} fresh rows, often because the startup duration is repeated. All 920 commands retained their original clean or failed labels. Every output outside the warning metrics agreed. {ref('Command-level pressure check','pressure')}")
    add('A warning requires at least 0.5 newtons of simulated opposed normal load for 10 ms. A parked wing still counts. Startup is assessed once per fill, even though its value repeats in every command row. The model omits capsule deformation. Neither the force criterion nor the overlap screen has been validated against damage in a physical dispenser.')
    add('## Screening and reproducibility')
    add(f"On the matched 24 single-capsule launches, the five-tooth half-stagger passed {n('isolated',WALK)['passed']} at 33°, {n('isolated',saw(5,.5,beta=90))['passed']} at 90°, and {n('isolated',START)['passed']} at 115°. The angle is the phase parameter in the vertical motion. The stairs travel ±2.7 mm along the feed direction and ±1.25 mm vertically. At 90° the path reduces to a line. A single launch cannot reveal a bridge in a loaded hopper.")
    add('Screening used six profiles at 25 µs with one seed. The synchronous one-cycle, 80% gain, trigger-one pulse tied the two-cycle, 45% gain, trigger-two pulse across the ranking criteria. A name tie-break picked the first. For eight teeth, 25% and 75% both passed 6/6. More fills also stayed within seven capsules on the stairs with 75%, which advanced to historical reranking.')
    add('The planned primary contrast used 72 fresh fills, 16 identical capsules per fill, and eight commands. We resampled the 12 whole seed groups 20,000 times with replacement, keeping six profiles together, and used the 2.5th and 97.5th percentiles. The spacing check used eight whole seeds separately. Intervals indicate variation among these starting layouts under the model. Other contrasts are exploratory with no adjustment for multiple comparisons.')
    add(f"{ref('All screening and comparison counts','cohorts')} · [Selection record](selection_261231_1437.md) · [Fresh starting layouts](../input/fresh_notes_261231_1432.md) · [Rebuild the tables with Python](../source/evidence_261231_1448.py)")
    return '\n\n'.join(messages)+'\n'

class Evidence:
    def __init__(self):
        self.pick,self.plans=plan()
        self.groups={}
        self.pending={}
        for tag,batch in self.plans.items():
            outcome=check_batch(tag,batch)
            if isinstance(outcome,str):self.pending[tag]=outcome
            else:self.groups[tag]=outcome
        assert all(k in self.groups for k in ('phase','tooth','offset','pulse','rerank','isolated'))
        assert self.pick=='n5_x50_b115_s1v1_c2_g100_t1'
        if 'fresh'in self.groups:
            assert not any(d['multi'] or d['pending'] for seq in self.groups['fresh'].values() for d in seq)
            rank=rate([d for seq in self.groups['fresh'].values()for d in seq])
            assert rank[0]['design']==WIDE and not rank[0]['stop'] and not rank[0]['metered']
        if 'spacing'in self.groups:
            x=next(pairs('spacing',self.groups['spacing'][N8[0]],self.groups['spacing'][N8[1]]))
            assert (x['gained'],x['lost'])==(16,5)
        assert len(self.groups['rerank'])==4
        assert all(len(p['q'])==16 for p in HOLD+EXTRA)
    def checks(self):
        r=self.groups
        assert sum(a['passed'] for a in r['phase'][SLIM])==20
        # Only the archived sweep has the same layouts with both phase settings.
        ledger=list(history(r,self.pick))
        assert len(ledger)==336
        assert sum(t['change']=='lost pass' and t['profile']=='BK1' and t['selected']for t in ledger)==4
        tie=rate([s for n,seq in r['pulse'].items() if n in TUNE_ORIGINAL and n!=SLIM for s in seq])[:2]
        assert all(tie[0][k]==tie[1][k] for k in ('passed','strict','metered','stop','press','clean'))
        assert [s['design']for s in tie]==[TUNE_ORIGINAL[3],Pulse(False,False,2,45,2).code]
        offsets=rate([s for n,seq in r['offset'].items()if n in [N8[1],N8[3]]for s in seq])
        assert all(s['passed']==6 for s in offsets) and offsets[0]['design']==N8[3] and offsets[0]['metered']>offsets[1]['metered']
        if 'fresh' in r:assert len(r['fresh'][self.pick])==72
        return dict(cohorts=[totals(t,n,q)for t,arms in r.items()for n,q in arms.items()],
                    starts=list(start_rows(r)),paired=list(contrasts(r,self.pick)),
                    historical=ledger,profiles=profile_table(r,self.pick),pressure=groupcheck(r))

    def report(self,preview=False):
        stamp_now=stamp()
        paths={tag:OUT/f'{tag}_{stamp_now}.csv'for tag in ('cohorts','starts','paired','historical','profiles','pressure')}
        tables=self.checks()
        md=make_report(self.pick,self.groups,paths,tables,bool(self.pending))
        for k,v in self.groups.items():print(k,len(v),'designs',sum(len(q)for q in v.values()),'verified starts')
        for tag,progress in self.pending.items():print(tag,progress)
        if preview:
            print(md)
            return
        if self.pending:raise RuntimeError('Incomplete studies. No results saved.')
        assert all(tables.values()) and sum(1 for _ in tables['profiles'])==6
        report=OUT/f'evidence_{stamp_now}.md'
        assert not any(path.exists() for path in [*paths.values(),report])
        for k,path in paths.items():write(path,tables[k])
        with report.open('x')as f:f.write(md)
        import re
        for link in re.findall(r'\]\(([^)]+)\)',md):assert (OUT/link).exists(),link
        print(report)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--available',action='store_true',help='Inspect completed studies in memory, without writing any files')
    Evidence().report(parser.parse_args().available)

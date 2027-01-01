"""Read only completed H24 tables. Run from the study root with PYTHONPATH=source.
--available displays progress without writing. Otherwise require the entire locked plan.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from datetime import datetime
import argparse, csv, hashlib, json, math, platform, re
from pathlib import Path
import numpy as np
import scipy
from scipy.stats import binomtest, norm
from confirm_261231_1606 import ARMS, CONTROL, DEVELOP, HOLDOUT, SPRINGS, advance
from scorecards_261231_1606 import ROOT, FIELDS, assess, batch_rows, read, split, total

OUT=ROOT/'analysis'
PLAN=OUT/'protocol_261231_1605.md'
BOOT_SEED=2612311605
REPS=50000
Z=float(norm.ppf(.975))
MORE='eligible_gap eligible_cross any_other_hit any_lip_cross fully_upstream guard_incomplete no_seat short_rest wrong_id startup_alert feed_alert drum_alert startup_overlap turn_overlap dry_pile'.split()
CONTRASTS=['passed','raw','all_flat','all_held','all_upstream','clean','empty','stalled','warning','overlap','multiple','follower_touch','any_other_hit']
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def interval(n,k):
    assert n>0 and 0<=k<=n
    p=k/n
    a=1+Z*Z/n
    c=(p+Z*Z/(2*n))/a
    h=Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n))/a
    return max(c-h,0.),min(1.,c+h)

def zero_bound(n):
    return -math.expm1(math.log(.05)/n)

def pct(n,d):
    return f'{100*n/d:.1f}%'

def label(k):
    return k.capitalize().replace('_spring',' + spring').replace('_fork',' + rigid')

def keyed(rows):
    data={q['signature']:q for q in rows}
    assert len(rows)==len(data)
    return data

def pair(reference,candidate,key):
    a,b=keyed(reference),keyed(candidate)
    assert a.keys()==b.keys()
    out=Counter()
    for sig,q in a.items():
        w=b[sig]
        assert (q['seed'],q['pill'],q['stock'])==(w['seed'],w['pill'],w['stock'])
        out[q[key],w[key]]+=1
    return dict(metric=key,n=len(a),left=sum(t[key] for t in a.values()),right=sum(t[key] for t in b.values()),
                gained=out[0,1],lost=out[1,0],both_yes=out[1,1],both_no=out[0,0],
                difference_pp=100*(out[0,1]-out[1,0])/len(a))

def primary(reference,candidate):
    # Pair by the full identity of the starting pile before drawing any replicates.
    a,b=keyed(reference),keyed(candidate)
    base=pair(reference,candidate,'passed')
    gains,losses=base['gained'],base['lost']
    n=gains+losses
    exact=float(binomtest(gains,n,.5,alternative='two-sided').pvalue) if n else 1.
    cross=min(1.,2*sum(math.comb(n,j)for j in range(min(gains,losses)+1))/2**n)
    assert math.isclose(exact,cross,rel_tol=1.e-10,abs_tol=0.)
    profiles=sorted(set(r['pill'] for r in a.values()))
    delta=[]
    for profile in profiles:
        keys=sorted((s for s in a if a[s]['pill']==profile),key=lambda s:a[s]['seed'])
        delta.append([b[s]['passed']-a[s]['passed'] for s in keys])
    diff=np.asarray(delta,dtype=np.int8)
    assert diff.shape==(6,40) and int(diff.sum())==gains-losses
    rng=np.random.default_rng(BOOT_SEED)
    draws=np.zeros(REPS,dtype=np.int32)
    for g in diff:
        draws+=g[rng.integers(0,len(g),size=(REPS,len(g)),dtype=np.int32)].sum(axis=1,dtype=np.int32)
    lo,hi=np.percentile(100.*draws/diff.size,[2.5,97.5])
    return dict(**base,control=reference[0]['design'],candidate=candidate[0]['design'],
                exact_two_sided_p=exact,alpha=.05,paired_stratified_percentile95_pp=[float(lo),float(hi)],
                seed=BOOT_SEED,replicates=REPS,profiles=profiles,draws_per_profile=40,
                rng='NumPy default_rng, independent uniform integers per profile and replicate')

def add_diagnostics(q,g):
    events=Counter()
    first=0
    for t in g:
        a=assess(t)
        # Separate recorded hits in interrupted windows from the narrower scorecard event.
        okseat=t['seat']>=0
        full=t['guard_deg']>=45
        single=t['status']=='complete' and t['drops']==1
        flags=dict(no_seat=not okseat,short_rest=okseat and t['settled_ms']<20,
                   guard_incomplete=not full,any_other_hit=bool(t['other_hit']),
                   any_lip_cross=t['gapmin']<0,eligible_gap=a['risky'],eligible_cross=a['entered'],
                   wrong_id=okseat and single and t['seat']!=t['exited'],
                   startup_alert=t['startup_ms']>=10,feed_alert=t['feed_ms']>=10,drum_alert=t['pinch_ms']>=10,
                   startup_overlap=t['settle_mm']>.25,turn_overlap=t['peak_mm']>.25,dry_pile=a['dry'])
        events.update({k:int(v) for k,v in flags.items()})
        valid=single and okseat and t['settled_ms']>=20 and full and t['seat']==t['exited'] and not t['pending']
        valid=valid and t['clearmin']>=.25 and not t['other_hit'] and all(
              not flags[k] for k in ('startup_alert','feed_alert','drum_alert','startup_overlap','turn_overlap'))
        assert bool(a['good'])==valid
        if not valid and not first:first=t['turn']
    assert bool(q['passed'])==(first==0)
    q.update({k:int(count>0) for k,count in events.items()})
    q.update(fully_upstream=int(len(g)==8 and not q['guard_incomplete'] and not q['any_lip_cross']),
             missing_commands=8-len(g),first_failure=first,
             recorded_hits=events['any_other_hit'],incomplete_guard_turns=events['guard_incomplete'])
    empty=[t for t in g if t['status']=='complete' and t['drops']==0]
    q.update(empty_turns=len(empty),empty_stairs_loaded=sum(t['on_stair']>0 for t in empty),
             empty_stairs_unknown=sum(t['on_stair']==t['in_stage']==0 for t in empty))
    assert q['empty_turns']==q['empty_stairs_loaded']+q['empty_stairs_unknown']+q['dry']
    assert not q['passed'] or q['raw']
    assert q['all_upstream']<=q['fully_upstream']
    assert q['follower_touch']<=q['any_other_hit']

def evaluate(tag,packs,names,step):
    groups=split(batch_rows(tag,packs,names,step))
    detail=defaultdict(list)
    for t in read(tag):
        assert t['drum']=='H24' and t['cycles']==8 and t['us']==step
        detail[t['design'],t['signature']].append(t)
    for name,rows in groups.items():
        assert Counter(x['pill'] for x in rows)==Counter(p['pill'] for p in packs)
        for q in rows:add_diagnostics(q,detail[name,q['signature']])
    return groups

def indicators(stage,rows):
    for name,items in rows.items():
        n=len(items)
        for field in FIELDS+MORE:
            k=sum(t[field] for t in items)
            lo,hi=interval(n,k)
            yield dict(stage=stage,design=name,metric=field,count=k,piles=n,rate=k/n,wilson95_low=lo,wilson95_high=hi,
                       zero_event_one_sided95_upper=zero_bound(n) if k==0 else '')

def mdtable(header,rows):
    return ['| '+' | '.join(map(str,r))+' |'for r in [header,['---']+['---:']*(len(header)-1),*rows]]

class Study:
    def __init__(self):
        self.candidate=advance()
        self.names=CONTROL+self.candidate
        self.plans={'screen':(DEVELOP,ARMS,12.5),'springs':(DEVELOP,SPRINGS,12.5),
                    'control':(HOLDOUT,CONTROL,12.5),'confirm':(HOLDOUT,self.candidate,12.5),
                    'finer':(HOLDOUT[:24],self.names,5)}
        self.files=[PLAN,Path(__file__).resolve()]
        self.files+=[ROOT/'source'/n for n in ('confirm_261231_1606.py','scorecards_261231_1606.py',
                     'spring_261231_1604.py','trials_261231_1602.py','changes_261231_1602.py',
                     'loader_261231_1601.py','orbits_261231_1433.cpp','monitor_261231_1601.hpp',
                     'feed_contacts_261230_1531.hpp','measure_261231_1227.hpp')]
        for pattern in ('development_2*.json','holdback_2*.json'):
            p,=(ROOT/'input').glob(pattern)
            self.files.append(p)
        self.loaded={};self.pending=[]
        assert len({p['seed'] for p in DEVELOP+HOLDOUT})==len({p['signature'] for p in DEVELOP+HOLDOUT})==288
        assert Counter(len(t['q'])for t in HOLDOUT)=={15:3,16:237}
        for tag,(packs,names,step) in self.plans.items():
            assert sorted(Counter(p['pill'] for p in packs).values())==[len(packs)//6]*6
            if not list((ROOT/'results').glob(tag+'_2*.csv')):
                self.pending.append(tag)
                continue
            f,=(ROOT/'results').glob(tag+'_2*.csv')
            self.files.append(f)
            self.loaded[tag]=evaluate(tag,packs,names,step)
        self.training={**self.loaded['screen'],**self.loaded['springs']}
        self.main={**self.loaded.get('control',{}),**self.loaded.get('confirm',{})}
        self.finer=self.loaded.get('finer',{})
        assert len(self.training)==12
        self.scores={n:total(rows) for n,rows in self.training.items()}
        rank=lambda n:(-self.scores[n]['passed'],self.scores[n]['stalled'],self.scores[n]['warning'],-self.scores[n]['raw'],n)
        assert self.candidate[-1]==min([s for s in SPRINGS if s!='stock_spring'],key=rank)
        snapshots=sorted(OUT.glob('selection_2*.json'))
        assert 'confirm' not in self.loaded or snapshots
        if snapshots:
            assert len(snapshots)==1
            chosen=json.loads(snapshots[0].read_text())
            assert chosen['control']==CONTROL and chosen['candidate']==self.candidate
            assert chosen['profiles']==Counter(p['pill'] for p in HOLDOUT)
            assert set(chosen['counts'])==set(SPRINGS)
            assert all(self.scores[k]==v for k,v in chosen['counts'].items())
            self.files.append(snapshots[0])
        self.test=primary(self.main[CONTROL[0]],self.main[self.candidate[-1]]) if len(self.main)==4 else None

    def totals(self):
        return {n:total(rows) for n,rows in self.main.items()}

    def comparison_rows(self):
        a,b,c,d=self.names
        for left,right in [(a,d),(a,b),(a,c),(b,d),(c,d)]:
            for key in CONTRASTS:
                yield dict(reference=left,candidate=right,**pair(self.main[left],self.main[right],key))

    def profile_rows(self):
        for pill in sorted({p['pill'] for p in HOLDOUT}):
            by={name:[q for q in g if q['pill']==pill] for name,g in self.main.items()}
            assert all(len(v)==40 for v in by.values())
            for k in ('passed','raw','stalled','warning','overlap','empty','follower_touch'):
                r=pair(by[self.names[0]],by[self.names[-1]],k)
                yield dict(pill=pill,**r,**{n:sum(v[k] for v in by[n]) for n in self.names})

    def resolution(self):
        first={p['signature']for p in HOLDOUT[:24]}
        for name in self.names:
            base=[q for q in self.main[name] if q['signature'] in first]
            fine=self.finer[name]
            assert len(fine)==len(base)==24
            for key in CONTRASTS:
                yield dict(design=name,**pair(base,fine,key))

    def csvs(self):
        starts=[r for items in self.loaded.values() for group in items.values() for r in group]
        assert len(starts)==12*48+4*240+4*24==1632
        return dict(piles=starts,counts=[r for stage,groups in [('development',self.training),('holdout',self.main),('finer',self.finer)]
                            for r in indicators(stage,groups)],differences=list(self.comparison_rows()),
                    strata=list(self.profile_rows()),resolution=list(self.resolution()))

    def brief(self):
        for n,r in self.totals().items():
            print(n,{k:r[k] for k in ['n','passed','raw','all_flat','all_held','all_upstream','warning','overlap','empty','stalled','multiple','follower_touch']})
        print('Pending',self.pending)
        if self.test:print('Primary',self.test)


    def markdown(self,paths,data):
        ref,assist,bare,selected=self.names
        stats=self.totals()
        p=self.test
        lo,hi=p['paired_stratified_percentile95_pp']
        raw=pair(self.main[ref],self.main[selected],'raw')
        current=lambda value:'+'+format(value,'.1f') if value>0 else format(value,'.1f')
        def count(name,field):
            return sum(r[field] for r in self.main[name])
        def rate(name,field):
            k=count(name,field);left,right=interval(240,k)
            return f'{k} · {100*k/240:.1f}% ({100*left:.1f}–{100*right:.1f}%)'
        def contrast(name,other,metric):
            b=pair(self.main[name],self.main[other],metric)
            return f"{current(b['difference_pp'])} ({b['gained']} / {b['lost']})"
        links={'piles':'Per-pile checks','counts':'Rates and bounds','differences':'Paired comparisons',
               'strata':'Profiles','resolution':'Time-step checks','test':'Test and file hashes'}
        dlabel=label(selected)
        md=['# Eight releases from a large-capsule pile',
            f"**{dlabel} met every requirement on {p['right']}/240 piles, compared with {p['left']}/240 for Stock.** "
            f"The paired difference was {p['difference_pp']:+.1f} percentage points (95% interval {lo:+.1f} to {hi:+.1f}). "
            f"Counting only eight completed single exits, the totals were **{raw['right']}/240 versus {raw['left']}/240** "
            f"({raw['difference_pp']:+.1f} points).",
            "These are simulation results for six large capsule profiles. A pile passes only if all eight releases pass. "
            "An early stall fails the pile, including the unattempted releases. The unassisted control uses the same eight-tooth staircase.",
            ' · '.join([f'[Protocol]({PLAN.name})',f'[Analysis]({Path(__file__).name})']+
                       [f'[{title}]({paths[key].name})'for key,title in links.items()]),
            '## Holdout comparison',
            'Each row uses the same 240 starting piles. Rates have approximate 95% Wilson intervals. Counts refer to whole piles.']
        def table(head,lines):
            md.append('\n'.join(mdtable(head,lines)))
        table(['Design','All requirements','Eight singles','Eight flat seats','Eight flat and clear'],
              [[label(k),rate(k,'passed'),rate(k,'raw'),count(k,'all_flat'),count(k,'all_held')]for k in self.names])
        best=max(self.names,key=lambda n:count(n,'passed'))
        high=max(self.names,key=lambda n:count(n,'raw'))
        md.append(f"**The outcome matters.** {label(best)} had the most full passes ({count(best,'passed')}/240) "
                  f"and achieved eight singles on {count(best,'raw')}/240 piles. {label(high)} had the most eight-single piles "
                  f"({count(high,'raw')}/240) and met all requirements on {count(high,'passed')}/240. "
                  "The holdout rankings are descriptive. The candidate for the locked test was chosen before these results.")
        md.append(f"**Locked test.** {p['gained']} piles gained a pass and {p['lost']} lost one. "
                  f"{p['both_yes']} passed both designs and {p['both_no']} failed both. "
                  f"The two-sided exact McNemar p-value was {p['exact_two_sided_p']:.4g} at a 0.05 threshold. "
                  "The percentile interval uses 50,000 paired resamples, drawing 40 piles with replacement inside each of six profiles. "
                  "Each profile receives equal weight. Only this paired test was prespecified for inference.")
        md.append(f"**Eight singles.** {raw['gained']} piles gained eight single exits and {raw['lost']} lost them. "
                  f"{raw['both_yes']} achieved eight singles on both designs and {raw['both_no']} achieved them on neither. "
                  "The single-exit count omits seating, clearance, identity, force, pending-exit, and overlap checks.")
        md.append('### What changed with geometry and supports')
        md.append("Values are percentage-point changes followed by gained / lost piles. These contrasts are descriptive. "
                  "The geometry changes the last two teeth, ramp, banks, and cover together. The support variant also changes the side guides.")
        table(['From','To','All requirements','Eight singles','Eight flat seats'],
              [[label(a),label(b),*[contrast(a,b,t) for t in ('passed','raw','all_flat')]]
               for a,b in [(ref,assist),(ref,bare),(bare,selected),(assist,selected)]])
        md.append('## What prevented a pass')
        md.append('Each pile appears once in the next table. Apply the columns from left to right and stop at the first unmet requirement. '
                  'The order makes the totals additive. It does not establish what caused the failure.')
        def partition(rows):
            stages=Counter()
            for q in rows:
                if not q['raw']:stage='count'
                elif not q['all_flat']:stage='seat'
                elif q['wrong_id'] or q['pending']:stage='identity'
                elif not q['all_held']:stage='guard'
                elif q['warning']:stage='warning'
                elif q['overlap']:stage='overlap'
                else:stage='pass'
                assert (stage=='pass')==bool(q['passed'])
                stages[stage]+=1
            assert sum(stages.values())==len(rows)
            return [stages[k] for k in ('count','seat','identity','guard','warning','overlap','pass')]
        table(['Design','Missed eight singles','Seat','Identity or pending','Clearance or touch','Force','Overlap','Pass'],
              [[label(k),*partition(self.main[k])]for k in self.names])
        md.append('These next observations can overlap. A completed empty release is distinct from a stall. '
                  'The overlap limit is 0.25 mm, including initial settling. A force warning requires at least 0.5 N of opposing load for at least 10 ms.')
        table(['Design','Any empty','Stall','Multiple','Pending','Any warning','Feeder¹','Drum','Overlap','Unattempted commands'],
              [[label(k),*[count(k,t)for t in ('empty','stalled','multiple','pending','warning')],
                sum(q['startup_alert'] or q['feed_alert'] for q in self.main[k]),count(k,'drum_alert'),count(k,'overlap'),count(k,'missing_commands')]
               for k in self.names])
        md.append('¹ Feeder includes startup. Warnings, contact overlap, and the assumed spring response do not measure shell damage.')
        md.append('**When a completed turn released nothing**, the last inventory sample before closure can help distinguish supply failures from downstream issues. '
                  'These are attempted turn counts. Inventory was sampled every 2.5 ms using capsule centers. A capsule on the stairs can still be far from the pocket.')
        table(['Design','Empty turns','Stairs occupied','Bare stairs, stock in stage','Neither region occupied'],
              [[label(k),*[count(k,t)for t in ('empty_turns','empty_stairs_loaded','dry','empty_stairs_unknown')]]
               for k in self.names])
        if all(count(k,'multiple')==0 for k in self.names):
            md.append(f"No multiple exits were observed. In each arm separately, the one-sided exact 95% upper bound for at least one observed multiple "
                      f"exit per scheduled pile was **{100*zero_bound(240):.2f}%**. Stalls can prevent later attempts. "
                      "This calculation uses 240 piles per arm. The arms share starts, and commands inside a pile are dependent.")
        md.append('### A follower can cross the lip and still clear the drum')
        md.append('An eligible window has a seated capsule flat for at least 20 ms and a recorded rotation through 45°. '
                  'The conservative margin is the greater of vertical clearance above the 22 mm drum radius and axial setback from the near drum end. '
                  'A margin below 0.25 mm fails the screen even without contact. Crossing the entry lip alone does not fail it.')
        table(['Design','Eligible turns','Below margin','Drum touch','Crossed lip','All eight flat, clear, and behind lip'],
              [[label(k),*[stats[k][t]for t in ('guardable','risky','hit','entered','all_upstream')]] for k in self.names])
        md.append(f"For {dlabel}, the follower crossed the lip on {stats[selected]['entered']:,} of "
                  f"{stats[selected]['guardable']:,} eligible turns. A follower touched the drum on {stats[selected]['hit']:,} eligible turns. "
                  "The supports can hold a capsule above the rotating surface even after its leading end has passed the lip.")
        md.append('The preceding four turn counts are descriptive. The last column counts piles. The following table uses piles throughout. '
                  'The last two columns include incomplete windows and attempts with no flat seat. In those cases the observer may track a leading capsule instead of a seated capsule.')
        table(['Design','Touch on eligible turn','Any recorded touch','Incomplete window'],
              [[label(k),*[count(k,t)for t in ('follower_touch','any_other_hit','guard_incomplete')]] for k in self.names])
        md.append('## Variation by profile')
        md.append('Each comparison uses 40 independently seeded piles per profile. Entries in design columns count piles meeting all requirements. '
                  'The last column gives Stock and the selected spring design in that order.')
        raw_by={r['pill']:r for r in data['strata'] if r['metric']=='raw'}
        table(['Profile',*[label(k)for k in self.names],'Gained / lost','Eight singles'],
              [[r['pill'],*[r[k] for k in self.names],f"{r['gained']} / {r['lost']}",
                 f"{raw_by[r['pill']]['left']} / {raw_by[r['pill']]['right']}"]for r in data['strata'] if r['metric']=='passed'])
        md.append('## Time-step sensitivity')
        md.append('The first 24 holdout layouts, four per profile, were rerun at 5 microseconds. Each pair below gives the original 12.5 μs result '
                  'followed by the 5 μs result. Changed classifications are counted even when the totals agree.')
        def fine(name,key):
            return next(r for r in data['resolution'] if r['design']==name and r['metric']==key)
        def change(name,key):
            r=fine(name,key)
            return f"{r['left']} → {r['right']}"
        table(['Design','All requirements','Pass changes','Eight singles','Warning','Overlap','Stall'],
              [[label(k),change(k,'passed'),fine(k,'passed')['gained']+fine(k,'passed')['lost'],
                *[change(k,f)for f in ('raw','warning','overlap','stalled')]]for k in self.names])
        coarse=fine(selected,'passed')['left']-fine(ref,'passed')['left']
        refined=fine(selected,'passed')['right']-fine(ref,'passed')['right']
        md.append(f'On these 24 pairs, the selected design minus Stock changed from {coarse*100/24:+.1f} to {refined*100/24:+.1f} points. '
                  'This subset measures numerical sensitivity. It supplies no additional independent holdout piles.')
        md.append('## How the candidate was chosen')
        md.append('Only changed geometries with springs were eligible. Rank by primary passes, then fewer stalled piles, fewer warning piles, '
                  'more piles with eight single exits, and alphabetical name. Stock stays the control even if it scores higher. '
                  'All 12 screening arms shared the same 48 development piles, eight per profile.')
        table(['Development design','Pass','Eight singles','Warning','Overlap','Stall'],
              [[label(n),*[self.scores[n][t]for t in ('passed','raw','warning','overlap','stalled')]]
               for n in sorted(self.scores,key=lambda n:(n.split('_')[0],n))])
        md.append('## Interpretation limits')
        lengths=[p['length']for p in HOLDOUT];diameters=[p['diameter']for p in HOLDOUT]
        md.append(f'Each starting pile uses one capsule profile. The tested lengths were {min(lengths):.2f}–{max(lengths):.2f} mm and diameters '
                  f'{min(diameters):.2f}–{max(diameters):.2f} mm. The holdout included 237 piles of 16 and three of 15. '
                  'All were retained. The primary check also requires the seated capsule itself to exit, with no pending exit, '
                  'no warning, and acceptable overlap. The [protocol](protocol_261231_1605.md) gives the complete position and angle limits.')
        md.append('The intervals reflect modeled starting-layout variation with the chosen contact law and control timing. '
                  'They do not include material uncertainty, sensor error, manufacturing tolerances, or wear. '
                  'The screen, holdout, fine-step repeats, and historical replays were kept separate. The results cannot establish real-world jam rates, '
                  'safe handling of medicine, or performance for other tablet shapes or full retail bottles.')
        return '\n\n'.join(md)+'\n'

    def report(self,preview=False):
        if self.pending:raise RuntimeError('Incomplete batches: '+', '.join(self.pending))
        data=self.csvs()
        tag=datetime.now().strftime('%y%m%d_%H%M')
        paths={key:OUT/f'h24_{key}_{tag}.csv' for key in data}
        paths['test']=OUT/f'h24_test_{tag}.json'
        paths['report']=OUT/f'h24_report_{tag}.md'
        text=self.markdown(paths,data)
        if preview:
            print(text);return
        if any(p.exists() for p in paths.values()):raise FileExistsError('Output timestamp already used')
        test=dict(self.test,files={str(p.relative_to(ROOT)):digest(p) for p in self.files},
                  software=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__))
        for key,rows in data.items():
            with paths[key].open('x',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        with paths['test'].open('x') as f:json.dump(test,f,indent=2,allow_nan=False)
        with paths['report'].open('x',encoding='utf-8') as f:f.write(text)
        for key,rows in data.items():
            with paths[key].open() as f:assert len(list(csv.DictReader(f)))==len(rows)
        assert all(p.is_file() and p.stat().st_size>0 for p in paths.values())
        assert all((OUT/p).is_file() for p in re.findall(r'\]\(([^)]+)\)',text))
        print(paths['report'])

if __name__=='__main__':
    opt=argparse.ArgumentParser(description=__doc__)
    opt.add_argument('--available',action='store_true',help='Check complete batches without writing')
    opt.add_argument('--preview',action='store_true',help='Print the full analysis without writing')
    args=opt.parse_args()
    study=Study()
    study.brief()
    if not args.available:study.report(args.preview)


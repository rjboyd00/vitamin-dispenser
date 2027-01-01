"""Reproduce all contrasts from persistent command records. Pile is the paired unit."""
from collections import Counter
from inspect_261231_0018 import *
from score_261230_1442 import dump,paired
from parts_261231_0028 import *
from mount_261231_0021 import PITCH,TILTS
from transition_261231_0018 import Entry

def matrix():
    return dict(drive=jobs(ARMS,TEST[:12],law=OFF,us=25,n=3),
        entry=jobs(SCREENS['quick']+SCREENS['old'],TEST[12:24],law=OFF,us=25,n=3)+jobs(SCREENS['old'],TEST[12:24],law=SHAKE,us=25,n=3),
        combined=jobs(GROUP,TEST[24:36],law=OFF,us=25,n=3),angle=jobs(PITCH,TEST[24:36],law=OFF,us=25,n=3),
        qualify=jobs(SHORTLIST,QUAL,law=OFF,us=12.5,n=5),confirm=tasks(ARMS_CHECK,12.5),parts=tasks(STAGE,12.5),
        refine=tasks(REPEAT,5),surface=tasks(MATERIAL,12.5))

def audit(tag,tasks):
    rows=records(tag)
    expected={(name,p['signature'],law): (p,us,n) for name,p,law,us,n in tasks}
    assert len(expected)==len(tasks)
    piles=[];misses=[]
    for key,g in group(rows,'design','signature','case').items():
        p,u,n=expected.pop(key)
        for t in g:
            assert float(t['us'])==u and int(t['cycles'])==n and t['pill']==p['pill'] and int(t['seed'])==p['seed']
            assert len(p['q'])==int(t['stock']) and p['drum']==t['drum']
            assert t['status'] in ('complete','stall','timeout') and int(t['pending'])==0
            ok=t['status']=='complete' and int(t['drops'])==1 and max(float(t[k]) for k in ('pinch_ms','feed_ms','startup_ms'))<10
            assert int(t['clean'])==int(ok) and float(t['initial_mm'])<1e-6
            assert int(t['drops'])>=0
            if empty(t):
                cols='design case us pill drum seed turn lead x y z yaw pitch overlip dy dz contact_throat contact_toe contact_pair'.split()
                misses.append(dict(batch=tag,**{s:t[s] for s in cols},site=location(t),primary_resistance=dominant(t),
                  **{k:v for k,v in t.items() if k.startswith('resist_')}))
        exits=[int(t['exited']) for t in g if t['drops']=='1']
        assert len(exits)==len(set(exits)) and all(0<=i<len(p['q']) for i in exits)
        piles.append(dict(batch=tag,**score(g)))
    assert not expected,tag
    return piles,misses

def compare(runs):
    out=[]
    def delta(label,ref,test):
        def data(key):
            return [r for r in runs if (r['batch'],r['design'],r['case'])==key]
        a,b=data(ref),data(test)
        assert len(a)==len(b)==48
        for metric in ['passed','strict','any_partial','any_deep','recurrent','press','stop','any_up']:
            diff=paired(a,b,metric)
            diffs=Counter()
            for s,sign in ((a,-1),(b,1)):
                for x in s:diffs[x['seed']]+=sign*x[metric]
            out.append(dict(comparison=label,baseline=' '.join(ref),test=' '.join(test),**diff,
                **{f'seed_{k}':diffs[k] for k in sorted(diffs)}))
    for batch in ('confirm','refine'):
        p=(batch,PRIMARY,OFF)
        for name,d,law in [('geometry',RAPID,OFF),('whole_change',STANDARD,OFF),('previous_shaken',STANDARD,SHAKE)]:
            delta(batch+'_'+name,(batch,d,law),p)
    for name,d,law in [('drive',LOW,OFF),('shake_added',PRIMARY,SHAKE)]:
        delta(name,('confirm',d,law),('confirm',PRIMARY,OFF))
    for k in (CAP,RAMP):
        delta(k,('confirm',RAPID,OFF),('parts',k,OFF))
        delta(k+'_to_whole',('parts',k,OFF),('confirm',PRIMARY,OFF))
    delta('softer',('surface',RAPID,'all_smooth_quiet'),('surface',PRIMARY,'all_smooth_quiet'))
    delta('resolution',('confirm',PRIMARY,OFF),('refine',PRIMARY,OFF))
    return out
def main():
    tag=stamp()
    runs=[];misses=[]
    for k,jobs_ in matrix().items():
        rr,mm=audit(k,jobs_);runs.extend(rr);misses.extend(mm)
    names=sorted(set(r['design'] for r in runs))
    assert len(names)==124
    geom=[dict(design=n,mount_deg=TILTS.get(n,0),**asdict(cases[n]),
         **{'toe_'+k:v for k,v in asdict(REG.get(n,Entry())).items()}) for n in names]
    assert sum(r['miss'] for r in runs)==len(misses)
    print(len(runs),'starts,',sum(r['turns'] for r in runs),'attempts,',len({s['signature'] for s in runs}),'distinct piles')
    print('multiple exits',sum(r['multi'] for r in runs))
    byarm=stats(runs,'batch design case us')
    bysize=stats(runs,'batch design case us drum')
    selected=[r for r in runs if r['batch'] in ('confirm','parts','refine','surface')]
    (ROOT/'analysis').mkdir(exist_ok=True)
    for prefix,table in dict(overview=byarm,by_size=bysize,piles=runs,misses=misses,designs=geom,
        profiles=stats(selected,'batch design case us pill drum'),paired=compare(selected)).items():
        dump(f'{prefix}_{tag}.csv',table)
    print(tag)
if __name__=='__main__':main()

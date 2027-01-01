"""Match torque-clock trials to original trials, exact control and sampling checks."""
from score_261230_0208 import Study, PHASES, collect, streak, dump, ROOT
from datetime import datetime
import json

def check():
    s = Study(PHASES + ['refine','clocks'])
    assert s.unique == 278
    table = []
    signatures = []
    for n, tag, suffix in ((1,'verify',''),(2,'sensitivity','.fine'),(4,'refine','.quarter')):
        native = collect(s.group(tag,'G140-L04'+suffix),'pill seed')
        held = collect(s.group('clocks',f'clock{n}'),'pill seed')
        assert len(held) == 12
        keys = sorted(held)
        assert set(keys).issubset(native)
        for key in keys:
            a,b = native[key][:2],held[key]
            assert a[0]['start_signature'] == b[0]['start_signature']
            if n==1:
                assert len(a)==len(b)
                for x,y in zip(a,b):
                    diff = [k for k in x if k!='design' and x[k]!=y[k]]
                    assert not diff,diff
        rows = [r for vv in held.values() for r in vv]
        flags = [r['pinch_ms']>=10 for r in rows]
        dense = [r['dense_pinch_ms']>=10 for r in rows]
        h = [int(streak(held[k],2)) for k in keys]
        orig = [int(streak(native[k],2)) for k in keys]
        signatures.append(h)
        table.append(dict(step_us=250/n,starts=len(keys),native_pairs=sum(orig),fixed_clock_pairs=sum(h),
                   changed_by_clock=sum(x!=y for x,y in zip(h,orig)),attempts=len(rows),
                   sampled_flags=sum(flags),dense_flags=sum(dense),
                   flags_changed=sum(x!=y for x,y in zip(flags,dense)),
                   max_normal_N=max(r['peak_opposed_N'] for r in rows),
                   dense_max_normal_N=max(r['dense_opposing_N'] for r in rows)))
    changed = sum(len(set(t))>1 for t in zip(*signatures))
    return s, table, changed

if __name__=='__main__':
    s, table, changed = check()
    print(s.stats, table, changed)
    stamp = datetime.now().strftime('%y%m%d_%H%M')
    dump(ROOT/'analysis'/f'timing_{stamp}.csv',table)
    dump(ROOT/'analysis'/f'ledger_{stamp}.csv',s.jobs)
    with (ROOT/'analysis'/f'total_{stamp}.json').open('x') as f:
        json.dump(dict(s.stats,changed_at_fixed_rate=changed),f,indent=2)

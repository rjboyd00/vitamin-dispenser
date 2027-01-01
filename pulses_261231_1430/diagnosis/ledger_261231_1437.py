"""Join failed commands to disjoint run groups. No physics is rerun."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime
import csv
HERE=Path(__file__).resolve().parent
def read(path):
    with path.open()as f:return list(csv.DictReader(f))
def key(row):return row['pill'],int(row['seed']),int(row['turn'])
def turns(rows):
    return ' '.join(str(x['turn'])for x in rows)
def digest(rows):
    return ', '.join('#'+str(x)for x in sorted(set(rows)))
def group_item(t,e):
    name=e[t]['class_at_closure']
    if name.startswith('shelf_'):return 'Shelf bridge'
    if name=='unseated_nose':return 'Unseated tip'
    assert name=='late_arrival'
    return 'Late arrival'
def main():
    data=read(HERE.parents[1]/'staging_261231_1226/results/extras_261231_1232.csv')
    old=[s for s in data if s['design']=='vee12_low2_r80_z45' and s['case']=='low23_quiet']
    assert len(old)==375 and len({s['signature']for s in old})==48
    fail={key(s):s for s in read(max(HERE.glob('failures_*.csv')))}
    empty={key(s):s for s in read(max((HERE.parent/'starvation').glob('empty_turns_*.csv')))}
    assert set(fail)=={key(s)for s in old if s['clean']=='0'} and len(fail)==57
    assert set(empty)=={k for k,t in fail.items()if t['issue']=='empty'} and len(empty)==40
    assert all(abs(float(fail[k]['closure_s'])-float(r['closure_s']))<1e-6 for k,r in empty.items())
    stalls=defaultdict(list)
    for t in read(max(HERE.glob('stall_bodies*.csv'))):stalls[key(t)].append(t)
    groups=defaultdict(list)
    for s in old:groups[key(s)[:2]].append(s)
    ledger=[]
    for (name,seed),seq in sorted(groups.items(),key=lambda u:(u[0][1],u[0][0])):
        if all(t['clean']=='1'for t in seq):continue
        assert [int(t['turn']) for t in seq]==list(range(1,len(seq)+1))
        assert len(seq)==8 or seq[-1]['status']=='stall'
        failed=[t for t in seq if t['clean']=='0']
        causes=defaultdict(list)
        observations=[]
        for t in failed:
            k=key(t);q=fail[k];kind=q['issue']
            assert q['status']==t['status'] and q['drops']==t['drops'] and float(t['end_s'])==float(q['end_s'])
            if kind=='stall':
                m='Drum stall'
                assert t['status']=='stall' and t['seat']=='-1'
                bodies=stalls[k]
                if len(bodies)==2:
                    note='Capsules '+' and '.join('#'+s['body']for s in bodies)+' lay at about 53° at closure'
                else:
                    assert len(bodies)==1
                    note=f"Capsule #{bodies[0]['body']} straddled the lip at 25° and triggered a drum warning"
            elif kind=='feeder':
                m='Feeder warning'
                assert t['drops']=='1' and float(t['feed_ms'])>=10
                top='parked V' if q['restriction']=='V' else 'cover'
                actor='Capsule #'+q['rail_body'] if q['load_path']=='direct' else 'Capsules #'+q['rail_body']+' and #'+q['upper_body']
                note=f"{actor} between stairs and {top} at peak load ({float(q['longest_ms']):.1f} ms warning)"
            else:
                m=group_item(k,empty)
                z=empty[k]
                if m=='Shelf bridge':
                    note=None
                elif m=='Late arrival':
                    note=f"Capsule #{z['feed_id']} reached stairs {float(z['feed_time_to_close_ms']):.0f} ms before closure and remained {-float(z['feed_tip_mm']):.1f} mm short"
                else:
                    note=f"Capsule #{z['feed_id']} extended {float(z['feed_tip_mm']):.1f} mm past the lip and exited on turn {z['feed_exit_command']}"
            causes[m].append(t)
            if note:observations.append((int(t['turn']),'Turn '+t['turn']+' · '+note))
        if 'Shelf bridge'in causes:
            bridge=[empty[key(s)]for s in causes['Shelf bridge']]
            if all(r['class_at_closure']=='shelf_single' for r in bridge):
                lead=digest(int(r['direct_id'])for r in bridge)
                note='One capsule commonly spanned both wings ('+lead+')'
            else:
                assert all(r['class_at_closure']=='shelf_pair' for r in bridge)
                pairs=sorted(set(s['pair_ids'].replace(' ',' and #')for s in bridge))
                note='Two capsules linked the wings ('+' or '.join('#'+pair for pair in pairs)+')'
            observations.append((int(bridge[0]['turn']),'Turns '+turns(bridge)+' · '+note if len(bridge)>1 else 'Turn '+turns(bridge)+' · '+note))
        group=list(causes)[0] if len(causes)==1 else 'Mixed'
        ledger.append(dict(profile=name,seed=seed,group=group,contributing_modes=' + '.join(causes),first_issue=failed[0]['turn'],failed_turns=turns(failed),
            observed_commands=len(seq),unrun_after_stall=8-len(seq),clean_commands=len(seq)-len(failed),exits=sum(int(t['drops'])for t in seq),
            **{k.replace(' ','_').lower()+'_turns':turns(causes[k])for k in ('Shelf bridge','Late arrival','Unseated tip','Feeder warning','Drum stall')},
            observations='. '.join(s for _,s in sorted(observations))+'.'))
    assert len(ledger)==28 and sum(q['observed_commands']for q in ledger)==215
    assert sum(q['clean_commands']for q in ledger)==158 and sum(q['exits']for q in ledger)==171
    dest=HERE/f"ledger_{datetime.now().strftime('%y%m%d_%H%M')}.csv"
    with dest.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(ledger[0]));w.writeheader();w.writerows(ledger)
    print(dest.name,len(ledger),Counter(r['group']for r in ledger))
if __name__=='__main__':main()

"""Reconstruct matched fills, force balance, and the common-edge sensitivity result."""
from summarize_261231_0102 import HERE, Counter, defaultdict, csv, datetime, median, data, group

def read(prefix):
    with max(HERE.glob(f'{prefix}_*.csv')).open() as f:
        return list(csv.DictReader(f))

def key(r):
    return r['pill'],int(r['seed']),int(r['turn'])

def by_window(rows):
    output=defaultdict(list)
    for r in rows:output[key(r)].append(r)
    return output

def retained_load(d,rows,edges,through):
    crossings=[r for r in rows if r['role']=='crossing']
    retained={int(r['id']) for r in crossings if float(r['top_mm'])>=88}
    assert len(crossings)==16 and len(retained)==16-through
    for r in crossings:
        if int(r['id']) in retained:
            assert float(r['first_fully_below_s'])==0
            assert abs(float(r['last_above_s'])-float(r['closure_s']))<1e-7
        else:
            assert float(r['first_fully_below_s'])>0 and float(r['last_above_s'])<1.3322625
    load=Counter()
    for r in rows:
        if int(r['id']) not in retained:continue
        if r['role']=='pair':assert int(r['other'])-54 in retained
        load[r['role']]+=float(r['jz'])
    assert abs(load['pair'])<1e-7
    gravity=len(retained)*d['weight_impulse']
    assert abs(sum(load.values())-gravity)<.0002*gravity
    assert all(int(e['id']) in retained and int(e['ticks'])==44800 for e in edges)
    double=sum(float(e['both_z']) for e in edges)
    return dict(drum=d['drum'],pill=d['pill'],seed=d['seed'],turn=d['turn'],closure_s=rows[0]['closure_s'],
                held=len(retained),ids=' '.join(map(str,sorted(retained))),
                weight_mNs=gravity,total_mNs=sum(load.values()),land_share=load['neck_land']/gravity,
                neck_share=load['neck']/gravity,shoulder_share=load['bottle_shoulder']/gravity,
                wall_share=load['bottle_wall']/gravity,coincident_pairs=len(edges),
                coincident_share=double/gravity,neck_excluding_seam_plus_shoulder=(load['neck']+load['bottle_shoulder']-double)/gravity)

def save(prefix,rows,stamp):
    dest=HERE/f'{prefix}_{stamp}.csv'
    with dest.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(dest.name,len(rows))

def main():
    leaders=data(max(HERE.glob('contacts_*.csv')))
    assert len(leaders)==240
    bottle=by_window(read('bottle'))
    seams=by_window(read('edges'))
    filtered=by_window(read('filtered'))
    assert len(bottle)==50 and len(filtered)==120
    fills=defaultdict(list)
    for d in leaders:fills[key(d)[:2]].append(d)
    summary=[]
    loads=[]
    for k,seq in sorted(fills.items()):
        assert [d['turn'] for d in seq]==[1,2,3,4,5]
        cumulative=0
        current=[]
        for d in seq:
            through=d['below']+cumulative
            assert through==seq[0]['below']
            if through<16:
                current.append(retained_load(d,bottle[key(d)],seams[key(d)],through))
            cumulative+=d['drops']
        if current:assert len(set(t['ids']for t in current))==1
        loads.extend(current)
        d=seq[0]
        row=dict(drum=d['drum'],pill=d['pill'],seed=d['seed'],through_first=d['below'],through_fifth=through,
                 drops=cumulative,clean=sum(s['clean']for s in seq),far=sum(s['nose']<-20 and not s['drops']for s in seq),
                 fifth_land_share=current[-1]['land_share'] if current else '',
                 fifth_coincident_share=current[-1]['coincident_share'] if current else '')
        if d['drum']=='H24':
            control=[filtered[key(s)][0]for s in seq]
            for s,t in zip(seq,control):
                assert s['drops']==int(t['baseline_drops']) and s['clean']==int(t['baseline_clean'])
                assert int(t['id'])>=0 and t['status']=='complete'
            row.update(filtered_through_first=int(control[0]['through_or_exited']),filtered_through_fifth=int(control[-1]['through_or_exited']),
                       filtered_drops=sum(int(t['drops']) for t in control),filtered_clean=sum(int(t['clean'])for t in control),
                       filtered_far=sum(float(t['tip_mm'])<-20 and not int(t['drops']) for t in control))
        summary.append(row)
    assert len(summary)==48 and len(loads)==50
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    save('loads',loads,stamp)
    save('fills',sorted(summary,key=lambda s:s['drum'],reverse=True),stamp)
    for drum in ('H24','H22'):
        for band in ('all','lone','partial','clear'):
            rows=[s for s in summary if s['drum']==drum and
                    (band=='all' or band==('lone' if s['through_first']==1 else 'partial' if s['through_first']<16 else 'clear'))]
            if not rows:continue
            print(drum,band,len(rows),'fills')
            for label in (['','filtered_'] if drum=='H24' else ['']):
                print(label or 'baseline', 'retained',sum(s[label+'through_first']<16 for s in rows),
                      'drops, clean, far', *(sum(s[label+m] for s in rows) for m in ('drops','clean','far')),
                      '5 clean',sum(s[label+'clean']==5 for s in rows))
    for band in ('all','lone','partial'):
        subset=[d for d in group(leaders) if band=='all' or (band=='lone')==(d['below']==1)]
        print(band,len(subset),'closure yaw >=45',sum(d['yaw']>=45 for d in subset),'rearward tooth impulse',sum(d['moving_net']<0 for d in subset))
        for field in ('brake','resist','net_resist'):print(field,Counter(d[field]for d in subset))
        for field in ('nose yaw forward reverse delta travel moving_net ledge_net rear_net side_net roof_net pair_net go_net return_net riser_net slope_net shelf_net pusher_net move_fraction bridge_fraction').split():
            vals=[d[field] for d in subset]
            print(field,'sum, min, median, max',*(round(f(vals),4)for f in (sum,min,median,max)))
if __name__=='__main__':main()

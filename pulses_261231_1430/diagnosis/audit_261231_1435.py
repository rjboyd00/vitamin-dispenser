"""Join replay, event timing, contact paths, drum drag, and closure poses."""
from peak_frames_261231_1434 import *
from collections import Counter
def read(prefix):
    with max(HERE.glob(prefix+'_*.csv')).open()as f:
        return list(csv.DictReader(f))
def key(r):
    return r['pill'],int(r['seed']),int(r['turn'])
def number(a):return round(float(a),7)
def describe(mode,item,when):
    n,top,w=item
    first,last=int(w[0,0]),int(w[-1,0])
    assert last-first+1==n
    subset=w[w[:,0]==top[0]]
    vectors=defaultdict(lambda:np.zeros(3))
    for q in subset:vectors[int(q[4])]+=q[17:20]*q[20]
    choices=[]
    for m in ([18,19,20] if mode[0]=='u' else [17]):
        if m not in vectors:continue
        for j,a in vectors.items():
            b=vectors[m]
            norm_a,norm_b=np.linalg.norm(a),np.linalg.norm(b)
            if a@b<-.5*norm_a*norm_b:
                choices.append((min(norm_a,norm_b),m,j))
    value,m,j=max(choices)
    assert abs(value-top[FIELDS.index(mode)])<1e-9
    label=lambda i:{16:'frame',17:'drum',18:'left_rail',19:'right_rail',20:'V'}.get(i,'pill_'+str(i))
    def parts(j):
        return ' '.join(str(int(i))for i in sorted(set(subset[subset[:,4]==j,5]))) if j>=16 else 'pill_'+str(j)
    return dict(body=int(top[3]),interval_start_s=number((first-1)*DT),interval_end_s=number(last*DT),duration_ms=number(n*.0125),
        start_from_closure_ms=number(((first-1)*DT-when)*1000),peak_step=int(top[0]),peak_s=number((top[0]-1)*DT),
        peak_from_closure_ms=number(((top[0]-1)*DT-when)*1000),peak_N=number(value),
        phase=['startup','park','open','dwell','release','bottom','return'][int(top[2])],
        motor=label(m),counterpart=label(j),motor_parts=parts(m),other_parts=parts(j),motor_N=number(np.linalg.norm(vectors[m])),
        opposing_N=number(np.linalg.norm(vectors[j])),x_mm=number(top[8]),y_mm=number(top[9]),z_mm=number(top[10]),
        pitch_deg=number(np.degrees(np.arcsin(abs(top[13])))),max_V_speed_mm_s=number(np.hypot(w[:,35],w[:,36]).max()),
        ms_since_burst_start=number(top[32]*1000),max_overlap_mm=number(w[:,21].max()))
def load_path(event,frame):
    contacts=defaultdict(list)
    for s in frame:
        if float(s['force_N'])>=.2:contacts[int(s['body'])].append(s)
    def find(body,zone):
        return [int(s['part'])for s in contacts[body]if int(s['part'])in zone and (zone!=(60,61)or int(s['peer']) in (18,19))]
    lead=event['body']
    neighbors={int(s['peer'])for s in contacts[lead] if int(s['peer'])<16}
    for a,b in [(lead,lead)]+[(i,h)for j in sorted(neighbors)for i,h in [(lead,j),(j,lead)]]:
        rail=find(a,(60,61))
        if not rail:continue
        for group,ids in [('V',(130,131)),('cover',(65,66,67))]:
            surfaces=find(b,ids)
            if surfaces:return dict(restriction=group,load_path='direct' if a==b else 'pair',rail_body=a,upper_body=b,
                rail_ids=' '.join(map(str,sorted(set(rail)))),upper_ids=' '.join(map(str,sorted(set(surfaces)))))
    raise ValueError(event)
def duplicates(win,x,y):
    def by_id(i):
        data=win[win[:,5]==i]
        assert len(set(data[:,0]))==len(data)
        return data
    a,b=map(by_id,(x,y))
    steps,ix,iy=np.intersect1d(a[:,0],b[:,0],return_indices=True)
    if not len(steps):return 0
    ds=np.linalg.norm((a[ix,14:20]-b[iy,14:20]).reshape(-1,2,3),axis=2)
    return int(np.sum(ds.max(axis=1)<.0001))
def main():
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    replay=read('replay')
    assert len(replay)==215 and all(int(r['verified_fields'])==121 for r in replay)
    frames=defaultdict(list)
    for r in read('peak_contacts'):frames[key(r)+(int(r['step']),)].append(r)
    poses={key(r)+(int(r['id']),):r for r in read('closure_poses')if r['stage']=='closure'}
    all_events=[];stalls=[];audit=[];all_failed=[]
    with np.load(max(HERE.glob('traces_*.npz'))) as data:
        assert data['fields'].tolist()==FIELDS
        for p,refs,turns in selected_turns(data):
            d=data[f"{p['pill']}_{p['seed']}"]
            for r,mode,longest,peak,seq in turns:
                is_feed=mode[0]=='u'
                a={k:r[k]for k in ('pill','seed','turn','status','seat','exited','drops','closure_s','end_s')}
                a.update(issue='feeder' if is_feed else 'stall',longest_ms=number(r['feed_ms' if is_feed else 'pinch_ms']),command_peak_N=number(r['feed_peak_N' if is_feed else 'peak_opposed_N']),peak_body=int(peak[1][3]),command_peak_step=int(peak[1][0]))
                assert abs(a['command_peak_N']-peak[1][FIELDS.index(mode)])<1e-6 and abs(a['longest_ms']-longest[0]*.0125)<1e-6
                details=[describe(mode,run,float(r['closure_s'])) for run in seq]
                all_events.extend(a|detail for detail in details)
                row=a|details[0]
                row['qualifying_intervals']=sum(e['duration_ms']>=10 for e in details)
                row['all_warning_bodies']=' '.join(map(str,sorted({e['body']for e in details if e['duration_ms']>=10})))
                if is_feed:
                    assert all(e['max_V_speed_mm_s']==0 for e in details if e['duration_ms']>=10)
                    row.update(load_path(details[0],frames[key(r)+(row['peak_step'],)]))
                else:
                    win=d[d[:,0]>round(float(r['end_s'])/DT)-16000]
                    for body in sorted(set(map(int,win[:,3]))):
                        q=win[win[:,3]==body]
                        rotor=q[q[:,4]==17]
                        if not len(rotor):continue
                        pose=poses[key(r)+(body,)]
                        s=a|dict(body=body,mean_drag_Nmm=number(-rotor[:,25].sum()/16000),
                          rotor_ticks=len(set(rotor[:,0])),slot_flare_duplicate_ticks=duplicates(q,123,124),throat_bore_duplicate_ticks=duplicates(q,95,118),
                          lead_rotor_part=int(max(set(rotor[:,5]),key=lambda part:-rotor[rotor[:,5]==part,25].sum())),
                          rotor_parts=' '.join(map(str,sorted(set(map(int,rotor[:,5]))))),frame_parts=' '.join(map(str,sorted(set(map(int,q[q[:,4]==16,5]))))),
                          **{k:number(pose[k])for k in ('x','y','z','pitch_deg','yaw_deg','tip_mm','tail_mm')})
                        stalls.append(s)
                    matched=[s for s in stalls if key(s)==key(r)]
                    row.update(restriction='drum/throat',load_path=' '.join(str(t['body'])for t in matched),mean_drag_Nmm=number(sum(t['mean_drag_Nmm']for t in matched)))
                audit.append(row)
    failure={key(s):s for s in audit}
    for r in replay:
        if int(r['clean']):continue
        all_failed.append(failure.get(key(r),{k:r[k] for k in ('pill','seed','turn','status','seat','exited','drops','closure_s','end_s')}|dict(issue='empty')))
    assert len(audit)==17 and len(stalls)==7
    for name,rows in [('failures',all_failed),('events',all_events),('stall_bodies',stalls)]:
        save(rows,HERE/f'{name}_{stamp}.csv')
        print(name,len(rows))
    print(Counter((s['restriction'],s['load_path'])for s in audit if s['issue']=='feeder'))
    print('feeder intervals',sum(s['qualifying_intervals']for s in audit if s['issue']=='feeder'))
if __name__=='__main__':main()

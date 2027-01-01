"""Map each complete empty turn to support and to the actual lead below the V shelf."""
from recover_261231_1431 import *
from collections import Counter
import math
def ids(k):
    return ' '.join(str(i) for i in k)
def number(a):return round(float(a),3)
def positions(v):
    x,y,z,ux,uy,uz=v
    return dict(x=number(x),y=number(y),z=number(z),yaw=number(np.degrees(np.arctan2(abs(ux),abs(uy)))),pitch=number(np.degrees(np.arcsin(abs(uz)))))
def save(tag,values):
    target=here/(tag+'_261231_1434.csv')
    with target.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(values[0]))
        w.writeheader();w.writerows(values)
    print(target.name,len(values))
def identify():
    with (here/'support_261231_1434.csv').open() as f:contacts=group(list(csv.DictReader(f)),'pill','seed','turn')
    T=np.load(here/'motion_261231_1431.npz')
    misses=[];allturns=[];person=[]
    for p in work:
        key=p['signature'];name=p['pill'];seed=p['seed']
        tr=T[key];t=tr[:,0];q=tr[:,2:-8].reshape(-1,16,6)
        moving=np.linalg.norm(tr[:,-4:-2],axis=1)>1e-8
        bursts=t[np.where(moving&~np.r_[False,moving[:-1]])[0]]
        h=(p['length']-p['diameter'])/2;r=p['diameter']/2
        on=(q[:,:,2]<44)&(q[:,:,1]<-21.675)
        lead=q[:,:,1]+h*abs(q[:,:,4])+r+12.675
        first=lambda a:np.where(a.any(0),np.argmax(a,0)*.005,9999)
        entry=first(on)
        lower=first(q[:,:,2]+h*abs(q[:,:,5])+r<88)
        cross=first(lead>=0)
        exits={int(v['exited']):int(v['turn']) for v in by[key] if int(v['drops'])}
        for j in range(16):
            person.append(dict(pill=name,seed=seed,id=j,below_neck_s=number(lower[j]) if lower[j]<9000 else '',stair_s=number(entry[j]) if entry[j]<9000 else '',nose_s=number(cross[j]) if cross[j]<9000 else '',exit_command=exits.get(j,'')))
        previous=0
        assert len(bursts)==int(by[key][-1]['bursts'])
        for g in by[key]:
            turno=g['turn'];turn=int(turno);close=float(g['closure_s']);end=float(g['end_s'])
            sample=(t>=close-.56)&(t<=close);beg=np.where(sample)[0][0]
            s=contacts[(name,str(seed),turno)];v=np.array([[float(a[k])for k in 'x y z ux uy uz'.split()] for a in s])
            b=s[0];before=int(b['bursts_to_close']);vis=int(g['visitors'])
            live=np.array([int(j['out'])==0 for j in s])
            act=(v[:,2]<44)&(v[:,1]<-21.675)&live
            released=(v[:,2]+abs(v[:,5])*h+r<88)&live
            stored=released&(v[:,2]>=44)
            low=live&(v[:,2]<44)
            tip=v[:,1]+np.abs(v[:,4])*h+r+12.675
            assert len(s)==16 and abs(float(b['t'])-close)<2e-6
            if empty(g):
                assert int(g['cleared'])==16 and g['seat']=='-1'
                assert int(g['on_stair'])==sum(act) and int(g['in_stage'])==sum(stored) and int(g['through'])==sum(released)
                assert not int(g['pending'])
                if not np.all(live==released):assert (name,seed,turn)==('size00',155505,1) and sum(live&(~released))==1
            peak=int(g['peak_on']);n=int(b['samples']);D=int(b['direct']);P=int(b['chain2'])
            assert D+P+int(b['chain3plus'])+int(b['none'])==n
            direct=max(range(16),key=lambda j:int(s[j]['both']))
            pair=max(((int(a[f'pair_{j}']),int(a['id']),j)for a in s for j in range(16)))
            lead_id=int(np.argmax(np.where(low,tip,-999))) if low.any() else None
            kind='other'
            if empty(g):
                if not any(low):
                    assert not any(act) and not on[sample].any()
                    kind='shelf_single' if D>.5*n else 'shelf_pair' if P>.5*n else 'shelf_other'
                elif tip[lead_id]>=0:kind='unseated_nose'
                else:
                    assert sum(act)==1
                    kind='late_arrival'
            event=entry[(entry>close)&(entry<9000)]
            out=dict(pill=name,seed=seed,turn=turn,status=g['status'],drops=int(g['drops']),class_at_closure=kind,closure_s=close,
                above_neck=int((live&(~released)).sum()),staged=int(stored.sum()),on_stair=int(act.sum()),downstream=int(low.sum()-act.sum()),
                staged_ids=ids(np.flatnonzero(stored)),stair_ids=ids(np.flatnonzero(act)),low_ids=ids(np.flatnonzero(low)),seat=int(g['seat']),archive_deck_id=int(g['deck_id']),
                step_peak=peak,distinct_visitors=vis,peak_dwell=int(on[sample].sum(1).max()),
                pulse_starts_to_close=before,pulse_starts_since_prev_end=before-previous,pulse_starts_in_dwell_5ms=int(((bursts>=close-.56)&(bursts<close)).sum()),
                new_pulses_whole_command=int(g['bursts'])-previous,
                next_first_visit_delay_s=number(event.min()-close) if len(event) else '',new_ids_before_end=ids(np.where((entry>close)&(entry<end))[0]),
                samples=n,direct=D,chain2=P,chain3plus=int(b['chain3plus']),unlinked=int(b['none']),
                pulse_samples=int(b['pulse_samples']),pulse_direct=int(b['pulse_direct']),
                direct_id=direct if D else '',direct_id_samples=int(s[direct]['both']),direct_with_cover=int(s[direct]['bridge_cover']) if D else 0,
                direct_with_rear=int(s[direct]['bridge_back']) if D else 0,pair_ids=ids(pair[1:]) if pair[0] else '',pair_samples=pair[0])
            previous=int(g['bursts'])
            for j,prefix in ((direct if D else None,'span'),(lead_id,'feed')):
                for k,val in positions(v[j] if j is not None else v[0]).items():out[prefix+'_'+k]=val if j is not None else ''
            out.update(feed_id=lead_id if lead_id is not None else '',feed_tip_mm=number(tip[lead_id]) if lead_id is not None else '',
                       feed_arrival_s=number(entry[lead_id]) if lead_id is not None and entry[lead_id]<=close else '',
                       feed_time_to_close_ms=round((close-entry[lead_id])*1000,1) if lead_id is not None and entry[lead_id]<=close else '',
                       feed_exit_command=exits.get(lead_id,''),feed_delta_y_mm=number(v[lead_id,1]-q[beg,lead_id,1]) if lead_id is not None else '')
            allturns.append(out)
            if empty(g):misses.append(out)
    return misses,allturns,person
if __name__=='__main__':
    misses,allturns,person=identify()
    assert len(allturns)==120 and len(misses)==40 and len(person)==240
    save('empty_turns',misses);save('matched_turns',allturns);save('identities',person)
    print(Counter(r['class_at_closure']for r in misses))

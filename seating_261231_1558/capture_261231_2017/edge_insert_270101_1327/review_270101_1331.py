"""Strict flags stay unchanged. A secondary diagnostic counts a tilted tablet only when its measured hull clears all boundaries."""
from pathlib import Path
import csv,collections,statistics
D=Path(__file__).resolve().parent
def read(file):return list(csv.DictReader(open(D/file)))
def yes(q,key):return q[key]=='True'
def skew(q):
    return bool(yes(q,'eligible') and yes(q,'angled_exit') and yes(q,'clean_cross') and q['diagnosis']=='orientation' and
        all(not yes(q,k)for k in ('escaped','clipping','trip','gate_miss')) and float(q['angle_end'])>178 and
        float(q['rim_clear'])>=.395 and min(float(q[k])for k in ('profile_side','entry_clear','stop_clear'))>=.05)
def summary(rows,label):
    counts={k:sum(yes(q,k)for q in rows)for k in 'counted_one angled_exit edge_seat edge_delivery margin_delivery safe_check inhibit overlap_flag pinch_flag contact_45 trip below_stairs clean_cross'.split()}
    rim=sum(yes(q,'counted_one')and float(q['rim_clear'])<.395 for q in rows)
    followers=sum(q['follower_clear']=='False' for q in rows)
    skewed=sum(skew(q)for q in rows)
    print(label,len(rows),counts,'rim risks',rim,'followers',followers,'skewed',skewed,'doubles',sum(int(q['lower'])>1 for q in rows))
    return dict(group=label,n=len(rows),**counts,rim_risk=rim,unclear_follower=followers,skewed=skewed)
if __name__=='__main__':
    p=read('pilot_270101_1329.csv');small=read('slim_270101_1330.csv')
    seeds=set(q['seed']for q in small)
    out=[]
    for name in ['Narrow','OnEdge','Slim']:
        rows=[q for q in p+small if q['design']==name]
        eligible=[q for q in rows if yes(q,'eligible')]
        if name!='Slim':
            out.append(summary(eligible,name+'_all_tablets'))
            out.append(summary([q for q in rows if not yes(q,'eligible')],name+'_capsules'))
        out.append(summary([q for q in eligible if q['seed']in seeds],name+'_thin'))
    with open(D/'summary_270101_1331.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)

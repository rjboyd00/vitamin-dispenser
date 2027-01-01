"""Verify paired trials and summarize speed comparisons. Standalone Python 3 + NumPy."""
from pathlib import Path
from collections import defaultdict, Counter
import csv,gzip,numpy as np
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'double_stop_270101_1503'
OTHER=HERE.parent/'gentle_270101_1444'
def data(stem,directory=HERE):
    path,=directory.glob(stem+'_??????_????.csv.gz')
    with gzip.open(path,'rt') as f:return list(csv.DictReader(f))
def group(rows,key):
    d=defaultdict(list)
    for row in rows:d[key(row)].append(row)
    return d
def index(r):return (r['case'],r['load'],r['rep'],r['us'])
def columns(rows,k):
    a=np.array([float(r[k])for r in rows])
    assert np.isfinite(a).all()
    return a
def pair_stats(tag,a,b,metric,dr,dc,test,rng):
    # Each model contributes an equal number of starts, including both successes and failures.
    ids=[r['case']for r in a];unique=sorted(set(ids))
    assert len(set(Counter(ids).values()))==1
    d=columns(b,metric)-columns(a,metric)
    model_delta=np.array([d[np.array(ids)==k].mean()for k in unique])
    sim=rng.choice(model_delta,(20000,len(unique))).mean(1)*100
    lo,hi=np.percentile(sim,[2.5,97.5])
    dc.append(dict(panel=tag,control=dr,test=test,metric=metric,n=len(d),models=len(unique),
        gained=int(sum(d>0)),lost=int(sum(d<0)),change_pp=round(100*d.mean(),3),
        lower95=round(float(lo),3),upper95=round(float(hi),3)))
def stats(rows,fields):
    return {k+'_'+name:round(float(np.percentile(columns(rows,k),q)),8)
            for k in fields for name,q in [('median',50),('p95',95)]}
def drum(rows):
    for r in rows:
        r.update(single=int(r['counted_one']=='True'),full=int(r['safe_check']=='True'),
            multi=int(int(r['lower'])>1),denied=int(int(r['turn'])<0),pinched=int(r['pinch_flag']=='True'),
            deep=int(r['overlap_flag']=='True'),stalled=int(r['stall']=='True'),solver=int(int(r['solver_code'])!=0))
        assert r['full']<=r['single']
    return rows
def floor(rows):
    out=[]
    for key,rs in group(rows,lambda r:(index(r),r['variant'])).items():
        a=rs[0].copy(); want={'last2':2,'pile':3}[a['load']]
        assert [int(r['cmd'])for r in rs]==list(range(1,len(rs)+1))
        assert len(rs)<=want and (len(rs)==want or not int(rs[-1]['next']))
        collected=0
        for r in rs:
            assert int(r['prior'])==collected
            ids=int(float(r['collected']))
            assert not ids&collected
            collected|=ids
            assert int(float(r['sunk']))==collected
            if int(r['drive_ok']):
                assert int(r['exits_n'])==int(r['confirmed'])==int(r['through'])==ids.bit_count()==1
                assert not any(int(r[k]) for k in ('extra','outside','below','overload','numerical'))
        a.update(arm=a['variant'],first=int(a['drive_ok']),ncommand=len(rs),
            complete=int(len(rs)==want and all(int(r['drive_ok'])and float(r['gap'])>0 for r in rs)),
            extra_any=int(any(int(r['extra'])for r in rs)),solver_any=int(any(int(r['numerical'])for r in rs)),
            stall_any=int(any(int(r['overload'])for r in rs)),guide_any=int(any(int(r['guide_stall'])for r in rs)),
            opened=int(float(a['obs_floor_speed_mm_s'])>0),
            first_one=int(int(a['exits_n'])==1),first_confirmed=int(a['confirmed']),
            first_blade=int(float(a['blade_N'])>=.50),more_than_one=int(any(int(r['exits_n'])>1 for r in rs)))
        out.append(a)
    return out
class Analysis:
    def __init__(self):
        self.rng=np.random.default_rng(2701011550)
        self.door=[];self.drum=[];self.changes=[];self.release=[];self.transit=[]
    def compare(self,tag,rows,arms,size,door=False):
        blocks=group(rows,lambda r:r['arm'])
        assert set(blocks)==set(arms)
        a=sorted(blocks[arms[0]],key=index)
        assert len(set(map(index,a)))==len(a)==size
        shared=('shape pose unit sensor_config trigger_s opened' if door else
            'shape pose seed stress delay dx dz left_bias right_bias dy uz dy2 uz2 cal_l cal_r').split()
        metrics=('first complete extra_any solver_any stall_any guide_any' if door else
                 'single full multi denied pinched deep stalled solver').split()
        for arm in arms:
            b=sorted(blocks[arm],key=index)
            assert len(b)==len(a)
            for l,r in zip(a,b):
                assert index(l)==index(r) and all(l.get(k)==r.get(k)for k in shared),(tag,arm,index(r))
            if arm!=arms[0]:
                for k in metrics:pair_stats(tag,a,b,k,arms[0],self.changes,arm,self.rng)
            for name,sub in [('all',b),*group(b,lambda r:r['load']).items(),*group(b,lambda r:r['shape']).items()]:
                line=dict(panel=tag,arm=arm,subset=name,n=len(sub),models=len(set(r['case']for r in sub)),
                          **{k:sum(r[k]for r in sub) for k in metrics})
                if door:
                    self.door.append(dict(**line,commands=sum(r['ncommand']for r in sub),
                        **{k:sum(r[k]for r in sub)for k in ['opened','first_one','first_confirmed','first_blade','more_than_one']}))
                else:
                    self.drum.append(dict(**line,**stats(sub,['any_peak_N','any_slip_mJ','stair_peak_N','jaw_peak_N','jaw_slip_mJ'])))
            if door:
                opened=[r for r in b if r['opened']]
                fields=['obs_floor_speed_mm_s','obs_floor_peak_N','obs_floor_impulse_Ns','obs_release_peak_N','obs_release_overlap_mm']
                both=[(l,r)for l,r in zip(a,b) if r['opened']]
                delta=np.array([float(r['obs_floor_peak_N'])-float(l['obs_floor_peak_N'])for l,r in both])
                ids=np.array([r['case']for l,r in both])
                # Varying number of approved openings per model. Resample models, then pool the openings.
                packs=[(delta[ids==i].sum(),sum(ids==i))for i in sorted(set(ids))]
                draw=self.rng.integers(len(packs),size=(20000,len(packs)))
                total,count=np.asarray(packs)[draw].sum(axis=1).T
                lo,hi=np.percentile(total/count,[2.5,97.5])
                self.release.append(dict(panel=tag,arm=arm,n=len(opened),models=len(packs),
                    lower_peak=int(sum(delta<0)),higher_peak=int(sum(delta>0)),
                    median_change_N=float(np.median(delta)),mean_change_N=float(delta.mean()),
                    lower95_mean_N=lo,upper95_mean_N=hi,**stats(opened,fields)))
            elif tag=='screen'and arm in ('normal','out3.5','out2.8','jaw110','jaw150','in3.2'):
                match=[r for l,r in zip(a,b) if l['single'] and r['single']]
                if arm.startswith('out'):
                    assert all(l['before_turn']==r['before_turn']for l,r in zip(a,b))
                assert all(float(r['latency_ms'])==1. for r in match)
                for r in match:r['from_motor_ms']=float(r['release_delay_ms'])+1.
                self.transit.append(dict(arm=arm,n=len(match),after_1s=sum(float(r['release_delay_ms'])>1000 for r in match),
                    **stats(match,['from_motor_ms','release_delay_ms','elapsed_s','outlet_mm_s','jaw_initial_max_mm_s','jaw_peak_N','peak_N_rotor'])))
    def run(self):
        screen=data('rates')+data('stairs')
        self.compare('screen',drum(screen),['normal','stair17','stair16','stair14','stair12','jaw110','jaw150','in3.2','out3.5','out2.8'],267)
        for tag,stem,older,n in [('additional','repeats','wing',534),('fine','precision','thin',267)]:
            controls=[dict(r,arm='normal')for r in data(older,OLD)if r['arm']=='sweepV75'and (tag=='fine'or r['rep']!='0')]
            self.compare(tag,drum(controls+data(stem)),['normal','stair17','jaw110'],n)
        for tag,stem,older,n in [('varied','mixedpanel','wait',324),('variedFine','varied_fine','fine',108)]:
            controls=[dict(r,arm='normal')for r in data(older,OTHER)if r['face']=='base']
            new=[dict(r,arm='stair'+r['stair_hz'])for r in data(stem)]
            self.compare(tag,drum(controls+new),['normal','stair17','stair16'],n)
        for tag,stem,arms,n in [('door','door',['long','open135','open180'],246),('doorFine','floorcheck',['long','open135'],82)]:
            rows=data(stem)
            if tag=='door':
                old=[r for r in data('repeat',HERE.parent/'recovery_270101_1201')if r['variant']=='long']
                new=[{k:r[k] for k in old[0]}for r in rows if r['variant']=='long']
                assert len(old)==523 and old==new
            self.compare(tag,floor(rows),arms,n,door=True)
        assert (self.door[0]['first'],self.door[0]['complete'])==(167,107)
    def save(self):
        for name in ['door','drum','changes','release','transit']:
            rows=getattr(self,name)
            with (HERE/f'{name}_270101_1550.csv').open('x',newline='')as f:
                writer=csv.DictWriter(f,fieldnames=rows[0])
                writer.writeheader();writer.writerows(rows)
if __name__=='__main__':
    analysis=Analysis();analysis.run();analysis.save()


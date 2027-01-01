"""Reuse the earlier conditional mass model with the new exit events. This does not simulate tray retention."""
import csv,gzip,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'weighing_270101_1243'))
from weigh_270101_1246 import Channel,M,np
def read(name):return list(csv.DictReader(gzip.open(D/name,'rt')))
events=read('events_270101_1507.csv.gz')
passed={(int(r['event']),r['scenario']):float(r['top_timed'])for r in read('across_detail_270101_1509.csv.gz')if r['ms']=='0.5'}
trials=256
rng=np.random.default_rng(693207)
def experiment():
    for e in events:
        if e['group']=='no_turn':continue
        j=int(e['event']);i=int(e['case']);n=int(e['lower']);nom=M[i]
        assert abs(nom-float(e['mg']))<.001
        m=np.full(trials,nom);a=m*(n>=1);b=m*(n>=2)
        seed=int(rng.integers(0,2**31-1))
        conditions=[('reference','across9'),('harsh','across9'),('bounce','across9')]
        if n:
            conditions.extend([('reference','half_cover'),('reference','invisible')])
        if n==2:
            conditions.extend([('reference','invisible_second'),('late','invisible_second'),('shunt','invisible_second'),
                               ('unknown','invisible_second'),('late','half_cover'),('lose_second','invisible_second')])
        if not n:conditions.append(('offset','across9'))
        for mode,sensor in conditions:
            code,net,ex=Channel().test(m,a,b*0 if mode=='lose_second'else b,np.random.default_rng(seed),'reference' if mode=='lose_second' else mode)
            f=passed[j,sensor];c=int(np.sum(code==0))
            yield dict(event=j,case=i,group=e['group'],truth=n,nominal_mg=round(nom,6),seed=seed,draws=trials,
               channel=mode,optic=sensor,optic_fraction=f,scale_candidates=c,both_equivalent=c*f,exceeded_budget=int(ex.sum()),
               separable_at_100mg=int(.7*nom>200))
if __name__=='__main__':
    rows=list(experiment())
    with open(D/'scale_270101_1510.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(len(rows))

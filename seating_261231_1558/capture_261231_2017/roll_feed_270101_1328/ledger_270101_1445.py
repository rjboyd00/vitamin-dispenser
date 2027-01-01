"""Read-only comparison of physics ledgers. Run with --save to create new CSVs once."""
from pathlib import Path
from collections import defaultdict,Counter
import csv,gzip,sys,itertools,hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
LAND=HERE.parent/'landing_270101_1307'
STAMP='270101_1445'
RNG=86752123
DRAWS=30000
MATCH='case shape load rep us stress pose dx dz delay left_bias right_bias insert dy uz dy2 uz2 cal_l cal_r'.split()
METRICS=['counted_one','safe_check','oval_caplet_starts','oval_caplet_counted','high_roll','flat_exit',
         'pinch_flag','stall','doubles','inhibit','early','trip','overlap_flag','unsafe_command',
         'unresolved','below_stairs','no_cross_turn','not_first_body','undertravel','lift_error']
PILOT={'step':('1328',12),'park':('1402',11),'lower':('1404',6),'seat':('1428',8),'split':('1436',10)}
LOADS=['solo','last2','pile']

def save(label,rows):
    if '--save'not in sys.argv:return
    with (HERE/f'{label}_{STAMP}.csv').open('x')as dst:
        w=csv.DictWriter(dst,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def flag(r,k):
    assert r[k]in ['True','False'],(k,r[k])
    return int(r[k]=='True')

def normalize(r):
    one=flag(r,'counted_one')
    safe=flag(r,'safe_check')
    oc=int(r['shape']in ('oval','caplet'))
    orient=one*oc
    t=float(r['tilt'])if orient else 0.
    lower=int(r['lower'])
    assert lower==int(r['exits'])+int(r['extra'])
    assert one==(lower==1 and flag(r,'one') and not flag(r,'early')and not flag(r,'unresolved'))
    assert safe==(flag(r,'intact_check')and not flag(r,'trip')and float(r['angle_end'])>178)
    if safe:
        assert one and all(flag(r,k)for k in ['seat','target_exited','held'])
        assert not any(flag(r,k)for k in ['pinch_flag','stall','overlap_flag','below_stairs','unsafe_command','trip'])
    if 'checked'in r:assert safe==flag(r,'checked')
    v=dict(oval_caplet_starts=oc,oval_caplet_counted=orient,high_roll=int(orient and t>75),
           flat_exit=int(orient and t<10),doubles=int(lower>=2),
           not_first_body=int(one and not flag(r,'focal_lower')))
    for k in ('high_roll','flat_exit'):
        if k in r:assert v[k]==flag(r,k)
    for k in ('undertravel','lift_error'):v[k]=int(r.get(k)=='True')
    for k in METRICS:
        if k not in v:v[k]=flag(r,k)
    return dict(r,**v)

def split(data,key):
    out=defaultdict(list)
    for item in data:out[item[key]].append(item)
    return dict(out)

def keyed(rows):
    by={r['seed']:r for r in rows}
    assert len(by)==len(rows)
    return by

def counts(group,arm,rows):
    return dict(group=group,arm=arm,n=len(rows),models=len(split(rows,'case')),
                **{k:sum(r[k]for r in rows)for k in METRICS})

def paired(group,before,after,a,b):
    """Multinomial pairs bootstrap by catalog model within panel × template strata."""
    left=keyed(a);right=keyed(b)
    assert left.keys()==right.keys()
    clusters=defaultdict(list)
    endpoints=['safe_check','counted_one']
    for seed,x in left.items():
        y=right[seed]
        assert all(x[k]==y[k]for k in MATCH)
        clusters[x['panel'],x['insert'],int(x['case'])].append([y[k]-x[k]for k in endpoints])
    order=sorted(clusters)
    delta=np.array([clusters[k]for k in order])
    assert delta.ndim==3
    block=delta.sum(1)
    rng=np.random.default_rng(RNG)
    sample=np.zeros((DRAWS,2),dtype=np.int64)
    for pair in sorted({k[:2]for k in order}):
        subset=block[[k[:2]==pair for k in order]]
        m=len(subset)
        sample+=rng.multinomial(m,np.full(m,1/m),size=DRAWS)@subset
    lo,hi=np.percentile(sample*100./len(a),[2.5,97.5],axis=0)
    for j,k in enumerate(endpoints):
        yield dict(group=group,before=before,after=after,measure=k,models=len(order),n=len(a),
                   old=sum(r[k]for r in a),new=sum(r[k]for r in b),gains=int((delta[:,:,j]>0).sum()),
                   losses=int((delta[:,:,j]<0).sum()),delta_pp=round(100*delta[:,:,j].mean(),3),
                   low95_pp=round(lo[j],3),high95_pp=round(hi[j],3),resamples=DRAWS,seed=RNG)

class Ledger:
    def __init__(self):
        self.manifest=[];self.summary=[];self.loads=[];self.models=[];self.comparisons=[]
        self.pilots=[];self.screen_effects=[];self.doubles=[];self.totals=[]
        self.selected={}
    def load(self,name,stamp,n,panel='',source=HERE):
        path=source/f'{name}_270101_{stamp}.csv.gz'
        with gzip.open(path,'rt')as stream:rows=list(csv.DictReader(stream))
        assert len(rows)==n,(path,len(rows))
        if source==LAND:rows=[dict(r,arm='stock')for r in rows if r['arm']=='local']
        result=[normalize(dict(r,panel=panel))for r in rows]
        self.manifest.append(dict(ledger=str(path.relative_to(HERE.parent)),available=n,used=len(rows),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return result
    def align(self,rows):
        for r in rows:
            baseline=self.baseline[r['seed']]
            assert all(r[k]==baseline[k]for k in MATCH)
            r['panel']=baseline['panel']
    def audit(self,label,arms,n,pilot=False):
        summary=self.pilots if pilot else self.summary
        comparisons=self.screen_effects if pilot else self.comparisons
        for arm,rows in arms.items():
            self.align(rows)
            assert len(keyed(rows))==n
            groups=split(rows,'case')
            repeats=['0']if pilot else ['0','1','2']
            for model,batch in groups.items():
                assert sorted((r['load'],r['rep'])for r in batch)==sorted(itertools.product(LOADS,repeats))
                assert len({r['panel']for r in batch})==1
                if not pilot:
                    self.models.append(dict(case=model,panel=batch[0]['panel'],shape=batch[0]['shape'],
                        insert=batch[0]['insert'],**counts(label,arm,batch)))
            summary.append(counts(label,arm,rows))
            for load,sub in split(rows,'load').items():
                self.loads.append(dict(load=load,**counts(label,arm,sub)))
            if not pilot:
                print(label,arm,*[summary[-1][k]for k in ('n','counted_one','safe_check','oval_caplet_counted','high_roll','flat_exit','pinch_flag','stall','doubles')])
        for old,new in itertools.combinations(arms,2):
            if pilot and old!='stock':continue
            comparisons.extend(paired(label,old,new,arms[old],arms[new]))
    def run(self):
        base=self.load('local','1319',540,'C',LAND)+self.load('fresh','1319',648,'D',LAND)
        parked=self.load('repeat','1416',864)
        widths=split(self.load('width','1437',864),'arm')
        transfer=split(self.load('transfer','1438',1296,'E'),'arm')
        corners=self.load('corner','1440',612)
        assert len(base)==864 and all(r['arm']=='park'for r in parked)
        self.baseline=keyed(base+transfer['stock'])
        assert len(split(list(self.baseline.values()),'case'))==132
        assert all(r['us']==('31.25'if r['panel']=='D'else '62.5')for r in self.baseline.values())
        self.align(parked+corners)
        self.audit('all_CD',{'stock':base,'park':parked},864)
        for insert in ['2074','9013']:
            self.audit('insert_'+insert,{name:[r for r in rows if r['insert']==insert]for name,rows in [('stock',base),('park',parked)]},288)
        narrow={'stock':[r for r in base if r['insert']=='7962'],'park':[r for r in parked if r['insert']=='7962'],
            'three':widths['three'],'corner':[r for r in corners if r['panel']!='E']}
        fresh={k:transfer[k]for k in narrow if k!='corner'}
        fresh['corner']=[r for r in corners if r['panel']=='E']
        self.audit('narrow_CD',dict(**narrow,one=widths['one'],bridge=widths['bridge']),288)
        self.audit('narrow_E',dict(**fresh,slow14=transfer['slow14']),324)
        self.audit('narrow_CDE',{k:narrow[k]+fresh[k]for k in narrow},612)
        for arm in narrow:
            for r in narrow[arm]+fresh[arm]:
                if r['doubles']:
                    self.doubles.append({k:r[k]for k in 'panel case shape load rep us seed arm turn lower lower_ids lower_s lower_x lower_y extra early outcome stall pinch_flag'.split()})
        ref=[r for r in narrow['stock']if r['panel']=='C'and r['rep']=='0']
        for name,(time,narms)in PILOT.items():
            arms=split(self.load(name,time,60*narms),'arm')
            assert len(arms)==narms
            if 'stock'in arms:
                for r in arms['stock']:assert all(r[k]==self.baseline[r['seed']][k]for k in METRICS)
            self.audit('pilot_'+name,{'stock':ref,**arms},60,True)
        all_data=[('inventory',self.manifest),('outcomes',self.summary),('paired',self.comparisons),
                  ('screens',self.pilots),('screen_pairs',self.screen_effects),('loads',self.loads),
                  ('models',self.models),('doubles',self.doubles)]
        for label,rows in all_data:save(label,rows)
        for r in self.comparisons:
            if r['group']in ('all_CD','narrow_CD','narrow_E')and r['before']in ('stock','three','park')and r['after']in ('corner','three','park'):
                print(*list(r.values())[:-2])
if __name__=='__main__':Ledger().run()

from feed_261230_1530 import *
from collections import Counter,defaultdict
import sys
def records(tag):
    path,=(ROOT/'results').glob(tag+'_2*.csv')
    with path.open() as f:return list(csv.DictReader(f))
def group(rs,*keys):
    v=defaultdict(list)
    for r in rs:v[tuple(r[k] for k in keys)].append(r)
    return v
def empty(r):return r['status']=='complete' and r['drops']=='0'
def location(r):
    if float(r['overlip'])>=0:return 'partial'
    if float(r['y'])<-40:return 'hopper'
    if float(r['y'])<-30:return 'entrance'
    return 'covered'
def dominant(r):
    walls='base left right toe roof throat rotor hopper other pair'.split()
    v=[float(r['resist_'+w]) for w in walls]
    return walls[int(np.argmax(v))] if max(v)>.01 else 'small'
def runscore(rs):
    r=rs[0]
    emptyset=[empty(t) for t in rs]
    rep=any(a and b for a,b in zip(emptyset,emptyset[1:]))
    assert [int(x['turn']) for x in rs]==list(range(1,len(rs)+1))
    assert len(rs)==int(r['cycles']) or rs[-1]['status']!='complete'
    assert all(x['status']=='complete' for x in rs[:-1])
    def anyflag(key):return any(float(x[key])>=10 for x in rs)
    crossings=[tuple(map(float,t.split(':'))) for t in rs[-1]['crossings'].split('|') if t]
    arrived=[t for t in crossings if t[1]>0]
    lips=[t for t in crossings if t[3]>0]
    return dict(design=r['design'],case=r['case'],us=float(r['us']),cycles=int(r['cycles']),pill=r['pill'],seed=int(r['seed']),drum=r['drum'],signature=r['signature'],
        turns=len(rs),clean=sum(int(t['clean']) for t in rs),passed=int(sum(int(t['clean']) for t in rs)==int(r['cycles'])),
        ordered=int(sum(int(t['ordered']) for t in rs)==int(r['cycles'])),miss=sum(emptyset),dry=int(any(emptyset)),repeat=int(rep),first_miss=int(emptyset[0]),
        stop=int(rs[-1]['status']!='complete'),stall=int(rs[-1]['status']=='stall'),pinch=int(anyflag('pinch_ms')),feed=int(anyflag('feed_ms') or anyflag('startup_ms')),
        multi=sum(int(t['drops'])>1 for t in rs),pending=sum(int(t['pending']) for t in rs),
        arrived=len(arrived),oriented=sum(t[2]<=10 for t in arrived),lips=len(lips),straight=sum(t[4]<=10 for t in lips),
        first_yaw=min(lips,key=lambda t:t[3])[4] if lips else None,
        aligned=int(any(t[4]<=10 for t in lips)),first_aligned=int(bool(lips) and min(lips,key=lambda t:t[3])[4]<=10),
        peak=max(float(t['peak_mm']) for t in rs),padN=max(float(t['pad_peak_N']) for t in rs))
def sequences(tag):
    return [runscore(rs) for rs in group(records(tag),'design','case','us','signature').values()]
def total(rs):
    vals=[r['first_yaw'] for r in rs if r['first_yaw']!=None]
    return dict(starts=len(rs),**{k:sum(r[k] for r in rs) for k in 'passed ordered turns clean miss dry repeat first_miss stop stall pinch feed multi pending arrived oriented lips straight aligned first_aligned'.split()},
        reach=len(vals),median=round(np.median(vals),2) if vals else None,peak=round(max(r['peak'] for r in rs),4),padN=round(max(r['padN'] for r in rs),4))
def summary(rows,keys='case us design'):
    return [dict(zip(keys.split(),key),**total(rs)) for key,rs in group(rows,*keys.split()).items()]
if __name__=='__main__':
    fields='starts passed clean miss repeat stop pinch feed multi reach first_aligned median peak'.split()
    print(fields)
    for t in sys.argv[1:]:
        for a in summary(sequences(t)):
            print(a['case'],a['design'].ljust(14),*[a[f] for f in fields])

"""Per-pile accounting. Completed empty cycles and interrupted turns are disjoint."""
from outcomes_261230_1534 import *
def score(rows):
    d=runscore(rows)
    miss=[t for t in rows if empty(t)]
    partial=[t for t in miss if float(t['overlip'])>=0]
    deep=[t for t in partial if float(t['overlip'])>=1]
    touched=[t for t in partial if float(t['contact_throat'])>0]
    mx=max(d['peak'],float(rows[0]['settle_mm']))
    return dict(**d,deep=len(deep),any_deep=int(bool(deep)),touch=len(touched),stuck=sum(float(t['dy'])<1 for t in deep),
        obstruction=sum(float(t['overlip'])>=1 and dominant(t)=='throat' for t in miss),
        upstream_toe=sum(float(t['overlip'])<0 and dominant(t)=='toe' for t in miss),partial=len(partial),upstream=len(miss)-len(partial),any_partial=int(bool(partial)),any_up=int(len(miss)>len(partial)),
        recurrent=int(any(empty(x) and empty(y) and float(x['overlip'])>=0 and float(y['overlip'])>=0 and x['lead']==y['lead'] for x,y in zip(rows,rows[1:]))),
        before=sum(float(t['y'])< -30 for t in miss),press=int(d['pinch'] or d['feed']),maxmm=mx,over=int(mx>.25),
        seated=sum(t['seat']==t['exited'] and t['exited']!='-1' and int(t['clean']) for t in rows),
        strict=int(d['passed'] and mx<=.25 and all(t['seat']==t['exited'] for t in rows)),
        both=int(d['stop'] or d['pinch'] or d['feed'] or mx>.25))
def collapse(rows):
    return [score(ts) for ts in group(rows,'design','case','us','signature').values()]
fields='passed strict ordered clean turns miss partial any_partial deep any_deep touch obstruction stuck upstream_toe recurrent upstream any_up before stop pinch feed press multi over both seated first_aligned'.split()
def stats(runs,keys='design case us'):
    out=[]
    for k,g in group(runs,*keys.split()).items():
        out.append(dict(zip(keys.split(),k),starts=len(g),**{key:sum(q[key] for q in g) for key in fields},peak=round(max(q['maxmm'] for q in g),4)))
    return out
def show(tag):
    def sortkey(t):return (t['strict'],t['passed'],-t['both'],t['clean'])
    keys='starts passed strict clean miss partial upstream stop pinch feed over peak'.split()
    print('design  law  us',' '.join(keys))
    for x in sorted(stats(collapse(records(tag))),key=sortkey,reverse=True):
        print(x['design'],x['case'],x['us'],*(x[q] for q in keys))
if __name__=='__main__':
    for k in sys.argv[1:]:show(k)

"""Compare a minimal tangency patch to the archived model without altering archived data."""
from verify_contacts_261230_1118 import *
import model_261230_1112 as engine
from series_261230_1113 import tasks
from evaluate_261230_1117 import write
from confirmation_261230_1114 import fresh
import sys
def activate():
    engine.BIN=ROOT/'build/softcontact_261230_1119'
    if not engine.BIN.exists():
        engine.BIN.parent.mkdir(exist_ok=True)
        subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/dispenser_261230_1119.cpp'),'-o',str(engine.BIN)],check=True)
def contacts():
    raw=[]
    for name in ('archived','patched'):
        if name=='patched':activate()
        for u,e,k in product([50,25,12.5,5],[.4,.65,.9],[4000,8000,16000]):
            s=Setting(us=u,rebound=e,k=k)
            a=collision(s,1,200.,0.);b=collision(s,-1,200.,0.);v=collision(s,-1,200.,150.)
            if name=='patched':
                assert abs(a-b)<1e-8 and abs(a-v)<1e-8 and 0<a<1
                if u==5:assert abs(a-e)<.006
            raw.append(dict(version=name,us=u,k=k,target=e,initial=a,reverse=b,reverse_moving=v))
    write(stamp(),'tangency',raw)
    print('Paired contact results',len(raw),'largest change under reversal',max(abs(r['initial']-r['reverse']) for r in raw if r['version']=='patched'),flush=True)
    check_limits()
    repeat()

def compare(tag,jobs):
    expected=read(tag)
    idx={}
    for r in expected:
        key=(r['design'],r['pill'],int(r['seed']),r['case'],float(r['us']),float(r['wall']),float(r['roll']),float(r['rebound']))
        idx.setdefault(key,[]).append(r)
    def one(job):
        k,p,c,s=job
        key=(k,p['pill'],p['seed'],c,s.us,s.wall,s.roll,s.rebound)
        x=idx[key];y=run(job)
        same=x==[{a:str(v) for a,v in row.items()} for row in y]
        return dict(batch=tag,design=k,pill=p['pill'],seed=p['seed'],us=s.us,case=c,wall=s.wall,roll=s.roll,
             rebound=s.rebound,turns=len(y),identical=int(same),
             pairs_before=int(len(x)==2 and all(int(r['clean']) for r in x)),
             pairs_after=int(len(y)==2 and all(r['clean'] for r in y)))
    for k,p,c,s in jobs:geometry(k,p['drum'])
    with ThreadPoolExecutor(6) as pool:
        data=list(pool.map(one,jobs))
    print(tag,len(data),sum(r['identical'] for r in data),'exact',flush=True)
    return data

if __name__=='__main__':
    contacts()
    rows=[]
    for tag in ('primary','properties'):
        rows+=compare(tag,tasks(tag))
    if 'large' in sys.argv:
        p=fresh()
        rows+=compare('confirmation',[(k,q,'fresh',Setting(us=u)) for u in [50,25,12.5] for k in ['G140-L04','G140'] for q in p if q['seed']<=97502])
    write(stamp(),'replay',rows)

"""Read only complete matched blocks. Keep discovery distinct from replication and safety flags visible."""
from pathlib import Path
from datetime import datetime
from contextlib import closing
from collections import defaultdict
import sys, csv, numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'flow'))
from campaign_261231_1625 import NAMES,read,inflate,EVENTS,CAUSE,LOADS,catalog,COUNT,BLOCK,NB
REF=['hopper-wing','stairs-stock','drum-stock-spring','line-wing']
def snapshot():
    with closing(read())as db:
        db.execute('BEGIN')
        state=db.execute('select state,trials,workers from heartbeat').fetchone()
        blocks=db.execute('select id/? from shots group by id/? having count(*)=? order by 1',(len(NAMES),len(NAMES),len(NAMES))).fetchall()
        rows={i for i, in blocks}
        print('state',state,len(rows),'complete blocks')
        n=0
        for b in (0,NB//2):
            ids=sorted(j-b*COUNT for j in rows if b*COUNT<=j<(b+1)*COUNT)
            if not ids:continue
            t=1
            while t<NB//2 and all(i+(b+t)*COUNT in rows for i in ids):t+=1
            results=defaultdict(list)
            for i in ids:
                case=catalog().cases[i]
                vals=[]
                for block in range(b,b+t):
                    start=(block*COUNT+i)*len(NAMES)
                    arr=np.stack([inflate(data)for data, in db.execute('select data from shots where id>=? and id<? order by id',(start,start+len(NAMES)))])
                    assert arr.shape==(len(NAMES),len(LOADS),BLOCK)
                    vals.append(arr)
                x=np.concatenate(vals,axis=2)
                metrics=[x['cause']==CAUSE.index('pass'),x['cause']==CAUSE.index('numerical')]
                metrics+=[(x['events']&(1<<EVENTS.index(k)))!=0 for k in ('one','double','pinch_flag','overlap_flag','stall')]
                results[case['id']].append(np.stack(metrics,-1).mean(2))
                n+=x.size
            obs=np.stack([np.mean(a,axis=0)for a in results.values()])
            print('reviewed',n,'matched attempts from',len(ids),'cases and',len(obs),'meshes')
            yield ('discovery'if b==0 else 'replication'),obs,t*BLOCK,len(ids),state

def compare(phase,x,reps,count,state):
    out=[]
    for load,sl in [('same',slice(None,3)),('mixed',slice(3,None)),*((l,slice(i,i+1))for i,l in enumerate(LOADS[:3]))]:
        sample=x[:,:,sl].mean(2)
        for ref in REF:
            module=ref.split('-')[0]
            js=[i for i,name in enumerate(NAMES)if name.startswith(module+'-')]
            j0=NAMES.index(ref)
            diffs=sample[:,js,0]-sample[:,[j0],0]
            rng=np.random.default_rng(270101)
            weights=rng.multinomial(len(x),np.full(len(x),1/len(x)),size=5000)
            lo,hi=np.percentile((weights@diffs)/len(x),[2.5,97.5],axis=0)
            for idx,j in enumerate(js):
                avg=sample[:,j].mean(0)
                out.append(dict(phase=phase,load=load,module=module,candidate=NAMES[j],baseline=ref,geometries=len(x),
                      cases=count,rounds=reps,live_saved=state[1],
                      **{k:round(100*v,4)for k,v in zip(('pass_pct','unresolved_pct','one_pct','double_pct','pinch_pct','overlap_pct','stall_pct'),avg)},
                      change_pp=round(100*diffs[:,idx].mean(),4),lo=round(100*lo[idx],4),hi=round(100*hi[idx],4)))
    return out
if __name__=='__main__':
    path=D/datetime.now().strftime('comparison_%y%m%d_%H%M.csv')
    report=[r for batch in snapshot()for r in compare(*batch)]
    if not report:raise SystemExit('No matched data.')
    with path.open('x')as f:
        writer=csv.DictWriter(f,fieldnames=list(report[0]))
        writer.writeheader();writer.writerows(report)
    for name in REF:
        same=sorted([r for r in report if r['baseline']==name and r['load']=='same'and r['phase']=='discovery'],
             key=lambda r:(-r['pass_pct'],r['double_pct'],r['unresolved_pct'],r['candidate']!=name,r['candidate']))
        for it in same:
            if it==same[0] or it['candidate']==name:print(it)
    print(path.name)

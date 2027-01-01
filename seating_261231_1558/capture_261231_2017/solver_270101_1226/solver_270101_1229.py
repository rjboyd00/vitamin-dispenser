"""Reproduce archived solver stops, examine the last contact manifold, and rerun paired starts."""
from pathlib import Path
import sys
from collections import Counter
LOCAL_HOME=Path(__file__).resolve().parent
SRC=LOCAL_HOME.parent/'throat_270101_1212'
sys.path.insert(0,str(SRC))
from check_270101_1217 import *

def archives():
    out=[]
    for t in (625,1250):
        with gzip.open(SRC/f'check_{t}_270101_1217.csv.gz','rt') as f:
            out+=list(csv.DictReader(f))
    assert len(out)==640
    return out

def run(arg):
    row,cls,us=arg
    i,l,a,r=int(row['case']),row['load'],row['arm'],int(row['rep'])
    key=seed(i,l,r)
    assert int(row['seed'])==key
    log.rows=[]
    q=cls(i,l,a,us)
    pose=hashlib.sha256(q.launch(key,l).tobytes()).hexdigest()[:16]
    assert pose==row['pose']
    code,tr,st=q.motion(key,l)
    rec=decode(score(q,code,tr,st))
    if cls is Study and us==float(row['us']):
        for k in ('solver_code','outcome','max_overlap_mm','success','double','stall'):
            assert str(rec[k])==row[k],(k,rec[k],row[k])
    d,m=q.data,q.model
    def label(g):
        b=m.geom_bodyid[g]
        if b==0:return 'rear' if g==76 and cls is Study else m.geom(int(g)).name or 'fixed'+str(g)
        return ['static','hopper','L','R','drum','gateL','gateR','pill'][min(7,b)]+str(g-np.flatnonzero(m.geom_bodyid==min(7,b))[0])
    contacts=[]
    if code:
        for c in d.contact:
            g,h=map(int,c.geom)
            if m.geom_bodyid[g]>=7:g,h,s=h,g,-1
            else:s=1
            contacts.append((-float(c.dist),label(g),label(h),c.frame[:3].copy()*s,c.pos.copy()))
    contacts.sort(key=lambda v:-v[0])
    opp,angle,depth='',None,None
    if contacts:
        for a2,b2,c2,n2,p2 in contacts[1:]:
            dot=float(n2@contacts[0][3])
            if c2==contacts[0][2] and a2>0 and dot<-.50:
                opp,angle,depth=b2,round(dot,5),round(a2,6)
                break
    def fmt(v):return ','.join(f'{x:.5g}' for x in v)
    return dict(case=i,load=l,arm=a,rep=r,seed=key,pose=pose,us=us,build=cls.__name__,arch_us=row['us'],
                arch_code=row['solver_code'],arch_outcome=row['outcome'],**rec,
                t_end=round(d.time,8),worst_s=round(st[1],8),worst_pair=f'{label(int(st[3]))} {label(int(st[4]))}',
                max_speed=round(st[6],3),top_pair=' '.join(contacts[0][1:3]) if contacts else '',
                opp=opp,cos=angle,opp_overlap=depth,
                manifest=' | '.join(f'{b} {c} {a:.6f} n={fmt(n)} p={fmt(p)}'for a,b,c,n,p in contacts))

def output(jobs,filename,workers=3):
    t=time.time();out=[]
    with open(LOCAL_HOME/filename,'x') as f,ThreadPoolExecutor(workers) as pool:
        for j,rec in enumerate(pool.map(run,jobs)):
            if j==0:
                w=csv.DictWriter(f,fieldnames=list(rec))
                w.writeheader()
            w.writerow(rec)
            out.append(rec)
            if (j+1)%20==0 or j+1==len(jobs):
                f.flush()
                print(filename,j+1,len(jobs),round(time.time()-t,1),flush=True)
    print(Counter((x['us'],x['solver_code'],x['top_pair'].split(' ')[0],x['opp']) for x in out))
if __name__=='__main__':
    output([(row,Study,float(row['us'])) for row in archives() if int(row['solver_code'])],'aborts_270101_1229.csv')


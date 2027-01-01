"""Conservative clearance bounds, replication of the earlier run, and the actual parameter list."""
from verification_261231_0109 import *
import math
ALL=list(dict.fromkeys(UNIQUE+TILT+COMMON+CROSS+[FREF,FCAND]))
def save(label,r):
    dest=ROOT/'analysis'/f'{label}_{stamp()}.csv'
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
    print(dest.name,len(r))
def bounds(name):
    items=shape(name,'H24')
    c=cases[name]
    lo=[];hi=[];moves=[]
    for part in items:
        p=np.array(part['vertices'])
        i=part['move']
        a,b=p.min(axis=0),p.max(axis=0)
        if i:
            assert i in (1,2)
            u=np.abs([0,c.ry,c.rz]);a-=u;b+=u
        if part['rotor']:
            r=np.hypot(p[:,0],p[:,2]).max()
            a[[0,2]]=-r;b[[0,2]]=r
        lo.append(a);hi.append(b);moves.append(i)
    lo,hi,moves=map(np.array,(lo,hi,moves))
    rows,cols=np.where((moves[:,None]!=0)&(moves[:,None]!=moves[None,:]))
    d=np.maximum(lo[cols]-hi[rows],lo[rows]-hi[cols]).max(1)
    return dict(pairs=len(rows),uncleared=int((d<=1e-6).sum()),bound_mm=round(float(d.min()),6) if len(d) else '')
def archive():
    prior={(x['signature'],x['turn']):x for x in csv.DictReader(next((ROOT/'check').glob('confirm*.csv')).open()) if x['design']==REF and x['case']==OFF and x['drum']=='H24'}
    fresh={(x['signature'],x['turn']):x for x in records('throat') if x['design']==REF}
    assert len(prior)==120 and prior.keys()==fresh.keys()
    assert all(all(fresh[key][k]==v for k,v in old.items()) for key,old in prior.items())
    print('120 turns match all',len(next(iter(prior.values()))),'old columns')
def designs():
    rows=[]
    for a in ALL:
        c=cases[a]
        custom=CAPS.get(a,Cap())
        rows.append(dict(design=a,verified_arm=int(a in FINALISTS),neck_mm=28 if a in OPEN else 23.8,**asdict(c),
                         **{'cap_'+k:v for k,v in asdict(custom).items()},pitch_mm=round(45.425/c.teeth,5),
                         phase_deg=0 if c.phase==1 else 180 if c.phase==-1 else c.phase,
                         beta_deg=max(0,c.delay-1000),**bounds(a)))
    print('arms',len(rows),'uncleared',[(r['design'],r['uncleared']) for r in rows if r['uncleared']][:15])
    assert all(not x['uncleared'] for x in rows if x['verified_arm'])
    save('geometry',rows)
if __name__=='__main__':archive();designs()

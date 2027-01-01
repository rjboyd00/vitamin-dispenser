"""Hypothetical one-shot controller and observation coverage. No device commands."""
from dataclasses import dataclass,fields
from pathlib import Path
import csv
import numpy as np
from weigh_270101_1246 import M

ROOT=Path(__file__).resolve().parent
CUP=ROOT.parent/'cup_motion_270101_1243'

@dataclass(frozen=True)
class Evidence:
    qualified_mass_and_error: bool=False
    known_product_lot: bool=False
    independently_empty: bool=False
    cup_present_continuous: bool=False
    mechanics_clear: bool=False
    preturn_clear: bool=False
    transfer_isolated: bool=False
    optical_count_one: bool=False
    integrity_clear: bool=False
    instrument_healthy: bool=False
    no_motion: bool=False

class OneRequest:
    """A negative or missing result latches. There is no automatic retry or refill."""
    def __init__(self):
        self.state='pending'
    def evaluate(self,ev,m,t,x,u=.10,e=5.,hz=20):
        if self.state=='hold':return self.state
        self.state='hold'
        if any(getattr(ev,f.name) is not True for f in fields(ev)):return self.state
        if not all(np.isfinite([m,u,e,hz])) or not(0<=u<1/3 and hz>0 and 0<=2*e<m*(1-3*u)):return self.state
        x=np.asarray(x,dtype=float);t=np.asarray(t,dtype=float)
        if x.shape!=(32,) or t.shape!=(32,) or not np.isfinite(x+t).all():return self.state
        if not np.allclose(np.diff(t.reshape(2,16),axis=1),1/hz,rtol=0,atol=1e-6):return self.state
        # Times referenced to start of the request, with pre-tare completed before it.
        if t[15]>=0 or t[16]<0:return self.state
        chunks=x.reshape(4,8)
        if np.ptp(chunks,axis=1).max()>6:return self.state
        if np.max(abs(np.diff(chunks.mean(1).reshape(2,2),axis=1)))>2:return self.state
        empty=x[:16].mean()
        if abs(empty)>5 or abs(x[16:].mean()-empty-m)>m*u+e:return self.state
        self.state='candidate'
        return self.state

def tests():
    names=[f.name for f in fields(Evidence)]
    ev=Evidence(**dict.fromkeys(names,True))
    t=np.r_[np.arange(-16,0)/20,2+np.arange(16)/20]
    x=np.r_[np.zeros(16),np.ones(16)*220]
    assert OneRequest().evaluate(ev,220,t,x)=='candidate'
    assert OneRequest().evaluate(ev,220,t,x,e=77)=='hold'
    for name in names:
        off=Evidence(**{k:k!=name for k in names})
        c=OneRequest()
        assert c.evaluate(off,220,t,x)=='hold'
        assert c.evaluate(ev,220,t,x)=='hold'
    c=OneRequest()
    assert c.evaluate(ev,220,t,x)=='candidate'
    assert c.evaluate(Evidence(),220,t,x)=='hold'
    assert c.evaluate(ev,220,t,x)=='hold'
    for fault in (x*0,x*2,x+10,x+np.sin(t*60)*12,x[:-1],np.where(t==t[24],np.nan,x)):
        assert OneRequest().evaluate(ev,220,t,fault)=='hold'
    stale=t.copy();stale[23]=stale[22]
    assert OneRequest().evaluate(ev,220,stale,x)=='hold'

def summarize(rows):
    out=[]
    for s in sorted(set(r['scenario'] for r in rows)):
        g=[r for r in rows if r['scenario']==s]
        assert len(g)==92
        resolved=[r for r in g if int(r['matched']) and not int(r['solver_code'])]
        single=[r for r in resolved if int(r['released'])==1]
        clean=[r for r in single if r['rest_s'] and int(r['stable'])==1 and int(r['caught'])==1 and not int(r['loss']) and not int(r['late'])]
        spans=np.array([float(r['end_s'])-float(r['rest_s'])for r in clean])
        waiting=np.array([float(r['rest_s'])-min(map(float,r['impact_s'].split('|')))for r in clean])
        out.append(dict(cup=s,rows=len(g),resolved=len(resolved),single_release=len(single),stationary_single=len(clean),
                        eligible_20Hz=int((spans>=.8-1e-9).sum()),eligible_40Hz=int((spans>=.4-1e-9).sum()),
                        eligible_50Hz=int((spans>=.32-1e-9).sum()),eligible_80Hz=int((spans>=.2-1e-9).sum()),
                        median_rest_ms=round(1000*np.median(waiting),1)if len(waiting)else '',
                        max_rest_ms=round(1000*max(waiting),1)if len(waiting)else '',
                        shortest_window_ms=round(1000*min(spans),1)if len(spans)else '',
                        typical_window_ms=round(1000*np.median(spans),1)if len(spans)else '',
                        double_to_one=sum(int(r['released'])>1 and int(r['caught'])==1 for r in resolved)))
    return out

def read_rows(name):
    with open(CUP/name)as f:return list(csv.DictReader(f))

if __name__=='__main__':
    tests()
    rows=read_rows('reviewed_270101_1248.csv')
    rows.extend(x for x in read_rows('insertion_270101_1247.csv') if x['scenario']=='lifted')
    assert len(rows)==552
    sums=summarize(rows)
    print(*sums,sep='\n')
    with (ROOT/'windows_270101_1249.csv').open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(sums[0]))
        w.writeheader()
        w.writerows(sums)
    with (ROOT/'replays_270101_1249.csv').open('x')as f:
        for k,r in enumerate(rows):
            m=M[int(r['case'])]
            early=bool(r['impact_s'])and float(r['impact_s'].split('|')[0])<float(r['turn_s'])
            span=float(r['end_s'])-float(r['rest_s'])if r['rest_s'] else 0.
            n=int(r['caught'])
            # An ideal static weight check on only what the simulator kept in the cup.
            level=n*m
            x=np.r_[np.zeros(16),np.full(16,level)]
            # Counterfactual 40 Hz test. Require enough observed rest before considering a candidate.
            t=np.r_[np.arange(-16,0)/40,float(r['end_s'])+np.arange(-16,0)/40]
            ev=Evidence(True,True,True,r['scenario'] in ('soft','hard','deep'),
                        not int(r['solver_code']) and bool(int(r['matched'])),not early,
                        not bool(int(r['late'])),int(r['throat_exits'])==1,True,True,
                        bool(span>=.4-1e-9 and int(r['stable'])==n))
            check=OneRequest().evaluate(ev,m,t,x,hz=40)
            assert check=='hold' or int(r['released'])==1
            z={key:r[key] for key in ('scenario','case','rep','load','pose','released','throat_exits','caught','loss')}
            z.update(early_contact=int(early),stationary_ms=round(1000*span),static_measured_mg=level,
                     mass_only_match=int(abs(m-level)<=m*.1+5),ideal_screen=check,
                     unqualified_screen=OneRequest().evaluate(Evidence(),m,t,x,hz=40))
            if k==0:
                w=csv.DictWriter(f,fieldnames=list(z))
                w.writeheader()
            w.writerow(z)

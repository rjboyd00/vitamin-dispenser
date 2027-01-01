"""Synthetic independent cup measurement. This never changes the mechanical scores."""
from dataclasses import dataclass
import sys,csv,gzip
from collections import Counter
from pathlib import Path
import numpy as np

DIR=Path(__file__).resolve().parent
LEDGER=DIR.parent/'interlock_270101_1227'
sys.path.insert(0,str(DIR.parent/'throat_270101_1212'))
from spacer_270101_1212 import lib

M=np.array([1000.*r['mass_g'] for r in lib.cases])
assert len(M)==12773 and np.all(M>0)
assert sum(bool(r.get('mass_proxy',True))for r in lib.cases)==12698

def read(name):
    with gzip.open(LEDGER/name,'rt') as f:
        return list(csv.DictReader(f))

def write(name,rows):
    with (DIR/(name+'_270101_1246.csv')).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def inventory():
    ix=np.argsort(M)
    twice=2*M[ix]
    pos=np.searchsorted(twice,M)
    other=ix[np.where(abs(twice[pos]-M)<=abs(twice[pos-1]-M),pos,pos-1)]
    delta=abs(2*M[other]-M)
    assert (delta<1e-8).sum()==1185
    print('Other double matches within 0, 1, 5 mg:',[(delta<=d+1e-8).sum()for d in [0,1,5]])
    write('masses',[dict(case=i,label=r['label'],mass_mg=M[i],proxy=int(bool(r.get('mass_proxy',True))),
                         other_case=other[i],other_double_mg=2*M[other[i]],difference_mg=round(delta[i],8),
                         max_net_error_at_10pct_mg=round(M[i]*.35,8))for i,r in enumerate(lib.cases)])
    write('separation',[dict(variation=u,net_error_mg=e,min_mass_exclusive_mg=round(2*e/(1-3*u),6),
                     n=len(M),mathematically_separable=int((M*(1-3*u)>2*e+1e-10).sum()))
                     for u in [.05,.10,.20,.25,.30] for e in [2,5,10,20,50]])

@dataclass(frozen=True)
class Channel:
    """Amounts and errors in mg. Two consecutive windows of 8 samples at 20 Hz per plateau."""
    error: float=5.
    variation: float=.10
    def test(self,m,a,b,rng,mode='reference'):
        n=len(m)
        # a and b are nominal masses actually landing on the pan, before an intentional fault.
        mean_noise, gain_sd, drift_sd, offset_sd, missing=.8,.002,.75,.5,.0005
        spread=.05
        if mode=='harsh':mean_noise,gain_sd,drift_sd,offset_sd,missing=2.,.02,3.,4.,.005
        if mode=='drift':drift_sd=10.
        if mode=='unknown':spread=.60
        if mode=='boundary':spread=.10
        phase=rng.uniform(-np.pi,np.pi,n)
        q=rng.uniform(-spread,spread,(n,2))
        actual=a*(1+q[:,0])+b*(1+q[:,1])
        # Independent empty verification is assumed unless the challenge intentionally defeats it.
        pre_mass=np.zeros(n)
        if mode=='leftover':pre_mass=m.copy()
        if mode=='residue':pre_mass.fill(10.)
        if mode=='halves':actual=m.copy()
        if mode=='shunt':actual*=.50
        if mode=='late':actual=a*(1+q[:,0])
        gain=1+rng.normal(0,gain_sd,n)
        common=rng.normal(0,1.,n)
        drift=rng.normal(0,drift_sd,n)
        delta=rng.normal(0,offset_sd,n)
        if mode=='offset':delta+=m
        t=np.arange(16)*.05
        time=np.r_[t-.80,t+.40]
        x=common[:,None]+pre_mass[:,None]*gain[:,None]+time*drift[:,None]
        x[:,16:]+=(actual*gain+delta)[:,None]
        # Synthetic residual signal. t=0 for these samples is 400 ms after nominal isolation.
        if mode=='bounce':
            x[:,16:]+=.45*m[:,None]*np.exp(-t/.65)*np.sin(2*np.pi*5.25*t+phase[:,None])
        if mode=='ring':
            x[:,16:]+=.30*m[:,None]*np.exp(-(t+.40)/.10)*np.sin(2*np.pi*5.25*t+phase[:,None])
        x+=rng.normal(0,mean_noise,x.shape)
        x=np.rint(2*x)/2
        dropout=(rng.random(x.shape)<missing).any(1)
        if mode=='dropout':dropout[:]=True
        avg=x.reshape(n,4,8).mean(2)
        stable=(np.ptp(x.reshape(n,4,8),axis=2)<=6).all(1)
        stable&=(abs(avg[:,1]-avg[:,0])<=2)&(abs(avg[:,3]-avg[:,2])<=2)
        empty=abs(x[:,:16].mean(1))<=5
        reading=x[:,16:].mean(1)-x[:,:16].mean(1)
        qualified=(1-3*self.variation)*m>2*self.error
        within=abs(reading-m)<=self.variation*m+self.error
        # The mass candidate is one input. It never clears a mechanical or identity veto.
        code=np.select([~qualified,dropout,~stable,~empty,~within],[1,2,3,4,5],default=0)
        return code,reading,abs(reading-actual)>self.error

def requests():
    rows=read('challenge_270101_1234.csv.gz')+read('package_270101_1236.csv.gz')
    groups=[]
    for x in rows:
        if x['us']!='62.5' or x['stress']!='1' or int(x['rep'])>=4:continue
        hw=x.get('hardware',x['arm'])
        if hw not in ('center','raised','Combined'):continue
        i,j=int(x['case']),int(x['rep'])
        mix=x['load']=='mixed'
        ids=[i,*np.random.default_rng(7753042+i*29+j).permutation([2074,12505,3661,12519])] if mix else [i]*5
        seq=[int(k) for h,k in enumerate(ids) if int(x['exit_mask'])&(1<<h)]
        assert len(seq)==int(x['exits']) and len(seq)<=2
        status='unresolved' if x['unresolved']=='True' else 'withheld' if int(x['turn'])<0 else ['empty','single','multiple'][len(seq)]
        groups.append(dict(seed=x['seed'],arm=hw,case=i,rep=j,load=x['load'],mixed=int(mix),status=status,
                           strict=int(x['success']=='True'),stall=int(x['stall']=='True'),unsafe=int(x['unsafe_command']=='True'),
                           expected_mg=M[i],exit_ids='|'.join(map(str,seq)),case_match=int(seq==[i]),
                           a=M[seq[0]] if seq else 0.,b=M[seq[1]] if len(seq)>1 else 0.))
    assert len(groups)==1104
    return groups

def simulate():
    rows=requests()
    trials=128
    primary=[x for x in rows if x['status'] not in ('unresolved','withheld')]
    take=lambda k:np.repeat([x[k] for x in primary],trials)
    m,a,b=map(take,['expected_mg','a','b'])
    for mode in ('reference','harsh','ring'):
        code,reading,e=Channel().test(m,a,b,np.random.default_rng(827419),mode)
        for x,c in zip(primary,code.reshape(-1,trials),strict=True):
            x[mode+'_candidates']=int((c==0).sum())
    for x in rows:
        x['simulations']=trials if x in primary else 0
        for k in ('reference','harsh','ring'):x.setdefault(k+'_candidates',0)
    write('requests',rows)
    out=[]
    for arm in ('center','raised','Combined'):
        for mix in (0,1):
            for s in ('unresolved','withheld','empty','single','multiple'):
                y=[x for x in rows if x['arm']==arm and x['mixed']==mix and x['status']==s]
                z=dict(arm=arm,mixed=mix,status=s,events=len(y),strict=sum(x['strict']for x in y),
                       correct_case_singles=sum(x['case_match']for x in y),stalls=sum(x['stall']for x in y),
                       synthetic_reads=sum(x['simulations']for x in y))
                for k in ('reference','harsh','ring'):
                    z[k+'_candidates']=sum(x[k+'_candidates']for x in y)
                z['reference_vetoed_stall']=sum(x['reference_candidates']*x['stall']for x in y)
                z['reference_among_strict']=sum(x['reference_candidates']*x['strict']for x in y)
                out.append(z)
    write('interlocks',out)
    print(*[x for x in out if x['arm']=='Combined'],sep='\n')
    return sorted(set(x['case'] for x in rows))

def stress(ids):
    assert len(ids)==23
    n=500
    m=np.repeat(M[ids],n)
    out=[]
    for mode,counts in [('reference',[0,1,2]),('boundary',[0,1,2]),('drift',[0,1,2]),
                        ('harsh',[0,1,2]),('unknown',[0,1,2]),('ring',[1]),('bounce',[1]),
                        ('leftover',[1]),('residue',[1]),('dropout',[1]),('halves',[2]),
                        ('shunt',[2]),('late',[2]),('offset',[0])]:
        for num in counts:
            code,reading,exceeds=Channel().test(m,m*(num>0),m*(num==2),np.random.default_rng(201531),mode)
            for j,i in enumerate(ids):
                sel=slice(j*n,(j+1)*n)
                cats=np.bincount(code[sel],minlength=6)
                out.append(dict(fault=mode,num=num,case=i,mass_mg=M[i],n=n,candidates=cats[0],separation=cats[1],
                      missing=cats[2],unstable=cats[3],tare=cats[4],outside=cats[5],measurement_error_gt5=exceeds[sel].sum()))
            print(mode,num,np.bincount(code,minlength=6),exceeds.sum())
    write('challenges',out)
if __name__=='__main__':
    inventory()
    stress(simulate())

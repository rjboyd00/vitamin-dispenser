"""One matched control replay. Never adds to the randomized denominators."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import sys, math, csv, json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from loading_261230_0027 import Guided,CheckedBottle,mj,np,orientations,vertices
screen=HERE.parent/'results/screen_261230_0027'
spec=json.loads(next(screen.glob('config*.json')).read_text())
rows=list(csv.DictReader(next(screen.glob('cycles*.csv')).open()))
PILL='BA1'
SEED=6104
class Probe(Guided):
    def __init__(self,c,init):
        super().__init__(c,init,SEED)
        self.times=[]; self.samples=[]; self.load=None
        self.phases={}; self.last=None
    def save_state(self,k):
        self.phases[k]=dict(t=round(self.d.time,7),angle=math.degrees(self.angle[0]),xyz=self.s.q[:,:3].tolist(),
                            rotation=orientations(self.s.q).tolist())
    def radial(self):
        self.load=self.d.time
        self.save_state('load')
        return super().radial()
    def advance(self,goal,speed):
        t=self.d.time
        tq=super().advance(goal,speed)
        if self.load is None:return tq
        ms=int(round((t-self.load)*1000))
        if ms in (35,100,200,230) and f'at{ms}' not in self.phases and abs(t-self.load-ms/1000)<1e-8:self.save_state(f'at{ms}')
        if (self.steps % 4)==0:
            self.times.append((self.d.time,math.degrees(self.angle[0]),self.d.qfrc_constraint[0]*1.e-6,tq*1.e-6))
        if ms<280 and self.steps%4==0:
            contacts=[]
            for i,ct in enumerate(self.d.contact):
                a,b=[int(self.m.geom_bodyid[v]) for v in ct.geom]
                w=np.zeros(6)
                mj.mj_contactForce(self.m,self.d,i,w)
                w*=1e-6
                vec=(w[:3] @ ct.frame.reshape(3,3))*(1 if b==1 else -1)
                moment=ct.pos[2]*vec[0]-ct.pos[0]*vec[2] if 1 in (a,b) else 0.
                if 1 in (a,b) or w[0]>.003:
                    contacts.append(dict(pair=[a,b],force_N=w[0],pos=ct.pos.copy().tolist(),rotor_Nmm=moment))
            assert abs(sum(r['rotor_Nmm'] for r in contacts)-self.d.qfrc_constraint[0]*1e-6)<1e-4
            self.samples.append((t,contacts))
        return tq

def run(chute):
    variant=chute+'.cradle.fixed'
    c=next(c for c in spec['configs'] if c['pill']==PILL and c['name']==variant)
    ref=next(r for r in rows if r['pill']==PILL and r['design']==variant and r['seed']==str(SEED))
    warnings=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        poses=CheckedBottle(dict(c,step=.00025,mu=.3)).pack(SEED)
        t=Probe(c,poses)
        r,=t.run(1)
        r.update(warnings=' | '.join(warnings),batch_limit_samples=t.full)
        diff={k:(str(r[k]),ref[k]) for k in ref if str(r[k])!=ref[k]}
        assert not diff,diff
        t.save_state('end')
        torques=Counter()
        contacts=Counter()
        samples=t.samples[-100:]
        for tm,records in samples:
            for rec in records:
                pair=sorted(rec['pair'])
                key='-'.join({0:'frame',1:'wheel'}.get(x,f'p{x-4}') for x in pair)
                contacts[key]+=rec['force_N']/len(samples)
                torques[key]+=rec['rotor_Nmm']/len(samples)
        k=int(np.argmax([-a[2] for a in t.times[:230]]))
        chosen=[t.samples[k],t.samples[-1]]
        print(chute,r['status'],r['exits'],r['seated'],r['lowest_deg'],t.phases['end']['angle'],t.phases['at230']['angle'],flush=True)
        print({k:round(float(v),4) for k,v in torques.items() if abs(v)>.0001},flush=True)
        print({k:round(float(v),4) for k,v in contacts.most_common(12)},flush=True)
        for j in [0,1]:
            print('pose',j,np.asarray(t.phases[['load','at230'][j]]['xyz']).round(2)[:7],flush=True)
        return dict(config=c,matched_fields=len(ref),pilot=r,states=t.phases,body_vertices=vertices(c).tolist(),
                    signals=t.times,signals_key=['time_s','angle_deg','constraint_Nmm','drive_Nmm'],
                    final100_in_probe_s=[samples[0][0],samples[-1][0]],mean_torque_Nmm=torques,mean_normal_N=contacts,
                    selected_contact_samples=chosen)
    finally:mj.set_mju_user_warning(old)

if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    info={k:run(k) for k in ['ledge','track']}
    assert info['track']['pilot']['start_signature']==info['ledge']['pilot']['start_signature']
    with (HERE/f'contact_trace_{stamp}.json').open('x') as f:json.dump(info,f)

"""Reproduce the chosen simulator run and save the full poses at highlighted times."""
from pathlib import Path
from datetime import datetime
import math,json,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'source'))
from hoist_261230_0137 import HoistTrial,CheckedBottle,orientations,mj,vertices,load,np
from tally_261230_0135 import clean

class Replay(HoistTrial):
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.dwell0 is None:return tq
        elapsed=(self.d.time-self.dwell0)*1000
        if abs(elapsed-round(elapsed))>1.e-5 or not 379<=elapsed<=970:return tq
        t=round(elapsed)
        if t in (380,390,395,425,440,445,448,450,455,460,465,480,500,510,535,542,550,560,565,580,600,620,635,650,665,680,695,710,735,750,765,780,805,815,830,840,850,860,880,900,920,935,960):
            contacts=self.d.contact
            force={}
            for j,(a,b) in enumerate(self.m.geom_bodyid[contacts.geom]):
                if min(a,b)==3 and max(a,b)>=4:
                    key=int(max(a,b)-4)
                    force[key]=force.get(key,0.)+self.d.efc_force[contacts.efc_address[j]]*1e-6
            self.samples.append(dict(turn=round(self.base/math.tau)+1,ms=t,drum_rad=self.angle[0]-self.base,
                in_mm=self.d.qpos[2],up_mm=self.d.qpos[3],xyz=self.s.q[:,:3].tolist(),
                rot=orientations(self.s.q).tolist(),bar_contact_N=force))
        return tq

def main():
    folder=ROOT.parent/'results'/'hoist_261230_0136'
    spec=json.loads((folder/'config_261230_0136.json').read_text())
    name,seed,turn=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    c,=[v for v in spec['configs'] if v['pill']=='size00' and v['name']==name]
    actual,=[r for r in load('hoist') if r['pill']=='size00' and r['design']==name and r['seed']==seed and r['turn']==turn]
    assert clean(actual) and actual['seated'] and actual['held_ms']>0 and not actual['follower_wheel_ms']
    assert mj.__version__==spec['engine']
    initial=CheckedBottle(dict(c,step=spec['pack_step'],mu=spec['pack_mu'])).pack(seed)
    sim=Replay(c,initial,seed)
    sim.samples=[]
    r=sim.run(turn)[-1]
    for k in ('start_signature','pause_signature','candidate','follower','pinch_ms','exits','drops','held_ms','sector_ms','brake_at_close_mm','lift_at_close','follower_wheel_ms','status','end'):
        assert str(r[k])==str(actual[k]),(k,r[k],actual[k])
    snaps=[s for s in sim.samples if s['turn']==turn]
    assert not sim.full
    print('Matched',r['seed'],r['turn'],r['design'],r['status'],r['held_ms'],r['sector_ms'])
    print('ms, angle, in, up, seat xz, follower xz, bar contact N')
    for f in snaps:
        print(f['ms'],*[round(n,3) for n in [math.degrees(f['drum_rad']),f['in_mm'],f['up_mm'],*f['xyz'][r['candidate']][::2],*f['xyz'][r['follower']][::2],f['bar_contact_N'].get(r['follower'],0.)]])
    path=ROOT/f"hoist_poses_{datetime.now():%y%m%d_%H%M}.json"
    with path.open('x') as out:
        json.dump(dict(folder=folder.name,config=c,row=r,samples=snaps,vertices=vertices(c).tolist()),out)
    print(path)
if __name__=='__main__':main()

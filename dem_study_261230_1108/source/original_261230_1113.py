"""Fixed torque-clock rerun with matching poses. Same reference classes, expanded integer period guard."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from collections import Counter
import csv,json,sys,time,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'source/reference_261230_1113/source'))
from score_261230_0208 import clean, ok
"""Hold the motor torque between 250 microsecond updates. Also observe contacts at every solver step."""
from drive_261229_2305 import Axial, Monitor, mj, np
from sensitivity_261230_0207 import FRESH, Sensitivity, change, experiment

class HeldMotor(Axial):
    def advance(self, goal, speed):
        period = round(self.cfg['motor_period'] / self.dt)
        assert period in (1,2,4,5,10,20) and not self.s.sliding and not any(self.tools)
        if self.steps % period == 0:
            tq = super().advance(goal, speed)
        else:
            # Only the torque is held. Keep the existing vibration, outlet, and force clocks.
            self.shake(goal)
            tq = float(self.d.qfrc_applied[0])
            mj.mj_step(self.m, self.d)
            self.steps += 1
            if self.steps % round(.001/self.dt) == 0: self.mon.observe(.001)
            if self.steps % round(.005/self.dt) == 0:
                self.departed.update(np.flatnonzero(self.s.q[:,2] < -32).tolist())
        self.continuous.observe(self.dt)
        self.observed_steps += 1
        return tq

class Clocked(Sensitivity, HeldMotor):
    def __init__(self, *args):
        super().__init__(*args)
        self.continuous = Monitor(self.s)
        self.observed_steps = 0

    def reset_cycle(self):
        super().reset_cycle()
        if hasattr(self,'continuous'): self.continuous.reset()

    def extra(self):
        assert self.observed_steps == self.steps
        return dict(super().extra(),dense_opposing_N=round(self.continuous.load,5),
                    dense_pinch_ms=round(1000*self.continuous.longest[1],5))


def run(job):
    c,pk,period,reference=job
    q=np.asarray(pk['q_before_offset'],dtype='<f8')
    assert hashlib.sha256(q.tobytes()).hexdigest()==pk['signature']
    us=250/period
    config=dict(c,step=.00025/period,motor_period=.00025,change='fixed_motor',base=c['name'])
    warning=[]
    old=mj.get_mju_user_warning()
    mj.set_mju_user_warning(warning.append)
    try:
        t=Clocked(config,q,pk['seed'])
        assert np.array_equal(t.s.q,pk['q']) and not t.d.qvel.any()
        rows=t.run(2)
        assert not warning and not t.full,(warning,t.full)
        assert len(rows)==2 or rows[-1]['status']!='complete'
    finally:mj.set_mju_user_warning(old)
    if period==1:assert len(reference)==len(rows)
    for i,row in enumerate(rows):
        row.update(warnings='',batch_limit_samples=t.full)
        if period==1:
            ref=reference[i]
            diff=[k for k in row if not k.startswith('dense_') and str(row[k])!=str(ref[k])]
            assert not diff,[(k,row[k],ref[k]) for k in diff]
        assert row['turn_step']==config['step'] and row['start_signature']==pk['signature']
        row.update(us=us,step_us=us,motor_period_us=250,clean=int(clean(row)),ordered=int(ok(row)),
                   dense_clean=int(row['status']=='complete' and row['drops']==1 and row['dense_pinch_ms']<10))
    return rows

if __name__=='__main__':
    data=json.loads((ROOT/'input/benchmark_261230_1110.json').read_text())
    k='G140-L04'
    periods=[1,5,10,20]
    jobs=[]
    for period in periods:
        for p in data['packs']:
            ref=sorted([r for r in data['baselines'] if r['pill']==p['pill'] and r['seed']==p['seed']
                       and r['design']==k and r['step_us']==250],key=lambda r:r['turn'])
            jobs.append((data['configs'][k][p['pill']],p,period,ref))
    output=ROOT/'results'/datetime.now().strftime('original_%y%m%d_%H%M.csv')
    print(output,'started',datetime.now(),flush=True)
    t0=time.monotonic()
    n=0
    with ProcessPoolExecutor(max_workers=5) as pool,output.open('x',newline='') as stream:
        for i,rows in enumerate(pool.map(run,jobs),1):
            if i==1:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
                writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            n+=int(len(rows)==2 and all(r['clean'] for r in rows))
            print(i,rows[0]['us'],len(rows),rows[-1]['status'],n,round(time.monotonic()-t0,1),flush=True)
            if i%12==0:n=0

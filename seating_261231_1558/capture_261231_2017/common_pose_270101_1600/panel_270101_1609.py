"""Only the first request is issued in each intact mechanism. Run inside the capture directory."""
from concurrent.futures import ThreadPoolExecutor
import csv,hashlib,time
from match_270101_1603 import Pair,d,w,loads,HERE,digest,np
from pathlib import Path
import sys
class First(Pair):
    def run(self):
        f,z=self.f,self.z
        def first_only(n,*args,**kwargs):
            assert n=={'solo':1,'last2':2,'pile':3}[self.load]
            return original(1,*args,**kwargs)
        original=f.series
        f.series=first_only
        assert w.trial.__globals__['probe'] is w.rec
        w.rec.schedule(.002,0.,0,0)
        try:rows,ts=w.baseline.simulate(f,self.load,'nominal')
        finally:w.rec.schedule(-1.,0.,0,0)
        r,=rows
        t,=ts
        assert r['cmd']==1 and r['wanted']==1
        a=z.trial()
        initial=z.arrays[0][0]
        np.testing.assert_allclose(initial[:-7*f.n],self.dp,rtol=0.,atol=1e-12)
        poses=initial[-7*f.n:].reshape(-1,7)
        assert np.array_equal(poses,f.q)
        delta=float(np.max(abs(t[0,:,9:16]-poses)))
        assert delta<1e-12
        h,c,s=f.frames[0]
        result=dict(**self.base,max_launch_delta=delta,
                  floor_sensor=hashlib.sha256(c.tobytes()+s.tobytes()).hexdigest()[:20],
                  drum_sensor=digest(z.errors),drum_seed=z.meta['seed'])
        fields='cmd unit drive_ok arrived local_pass numerical through foreign uncommanded shoe_N roller_N missed outside below flags outcome pin_return released confirmed spurious overload rail_N trigger_s wrong code pulses guide_stall active_mm max_mm exits_n exits down_mask wait blade_N opposed_s return_blade_N obs_13_trajectory'
        result.update({'floor_'+k:r[k] for k in fields.split()})
        fields='seen attempt turn end unresolved inhibit unsafe_command outcome solver_code max_overlap_mm opposing_ms neck_s lip_s out_s success neck_pass approach oriented seat held upstream double stall overlap_flag pinch_flag escaped gate_closed any_in_pocket cleared_all target_exited lower extra early first_fall counted_one no_warning_one below_stairs safe_check jaw_peak_N'
        result.update({'drum_'+k:a[k] for k in fields.split()})
        return result
def task(job):return First(*job).run()
def panel(jobs,path,workers=5):
    t=time.monotonic()
    with ThreadPoolExecutor(workers) as pool, path.open('x')as file:
        for j,row in enumerate(pool.map(task,jobs),1):
            if j==1:
                writer=csv.DictWriter(file,fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            if j==1 or j%10==0 or j==len(jobs):
                file.flush()
                print(j,len(jobs),round(time.monotonic()-t,1),flush=True)
if __name__=='__main__':
    if 'smoke' in sys.argv:
        for l in loads:
            row=task((12541,l,611))
            print(l,row['floor_code'],row['drum_solver_code'],row['floor_trigger_s'],row['drum_turn'])
    else:
        jobs=[(i,l,611) for i in d.group17 for l in loads]
        np.random.default_rng(2701011605).shuffle(jobs)
        panel(jobs,HERE/'paired_270101_1609.csv')

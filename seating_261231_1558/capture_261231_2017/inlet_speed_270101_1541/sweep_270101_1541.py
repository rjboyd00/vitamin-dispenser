"""Matched speed study of the large softgel inlet, prior to any handoff."""
import ctypes
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'double_stop_270101_1503'))
from contact_270101_1517 import (Fish, OUT_J, Long, make_trial, plans, fish, pads, ref, guarded, original,
                                 partial, np, run_batch, gzip, csv, replace)

class SpeedTrace(Fish):
    def solver(self,*args):
        result=super().solver(*args)
        report=np.ctypeslib.as_array((ctypes.c_double*1120).from_address(args[-1]))
        self.torque,self.saturated,self.lost,self.rev=report[[11,12,17,20]]
        return result
    def trial(self):
        assert self.base.drive()[1]==self.opt.hz
        row=super().trial()
        assert row['status']==0 and self.torque<=4.00001
        return dict(**row,arm=self.face.name,opening=12.,hz=self.opt.hz,
                    torque_Nmm=self.torque,saturated_s=self.saturated,below95_s=self.lost,
                    revolutions=self.rev,mean_hz=self.rev/row['stop'])

def key(r):
    return (int(r['case']),r['load'],int(r['rep']),r['face'])

def reference(name):
    with gzip.open(next(OUT_J.glob(name+'_*.csv.gz')),'rt') as f:
        data={key(r):r for r in csv.DictReader(f) if r['arm'] in ('base','both')}
    assert len(data)==270
    return data

def simulate(job,baseline,offset,speeds):
    rows=[]
    for hz in speeds:
        for face in (ref,pads[2]):
            q=make_trial(job,replace(guarded,hz=hz),{job[0]:Long},offset,
                         partial(SpeedTrace,profile=original,face=face))
            r=q.trial()
            if hz==18 and baseline:
                a=baseline[key(r)]
                delta=[k for k,v in a.items() if v and str(r[k])!=v]
                assert not delta,(key(r),delta)
            rows.append(r)
    assert len({(r['pose'],r['seed'])for r in rows})==1
    return rows

if __name__=='__main__':
    mode=sys.argv[1]
    us,name={'main':(31.25,'long'),'fine':(15.625,'large')}[mode]
    jobs=plans(fish,range(15),us)
    np.random.default_rng(1541).shuffle(jobs)
    fn=partial(simulate,baseline=reference(name),offset=516000000,speeds=(18.,16.5,15.,12.))
    run_batch(jobs,OUT/(mode+'_270101_1541.csv.gz'),fn,4)

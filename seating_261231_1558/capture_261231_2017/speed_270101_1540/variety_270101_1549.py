"""Replay the varied earlier insert panel with the same grip and the same observation window."""
from stairs_270101_1541 import *
import settle_270101_1450 as setup
def variant(job):
    i=job[0];cls=valid[i]
    profile=setup.corrected(i)[0] if cls==setup.Narrow else setup.original
    rows=[]
    for hz in (17,16):
        ctrl=replace(setup.guarded,hz=hz)
        engine=partial(setup.Monitor,face=setup.ref)
        r,=setup.try_all(job,[profile],{i:cls},307000000,ctrl,engine)
        prior=controls[key(r)]
        assert prior['pose']==r['pose'] and r['arm']==prior['arm'] and r['face']=='base'
        rows.append(dict(**r,stair_hz=hz))
    return rows
if __name__=='__main__':
    fine='fine'in sys.argv
    controls={key(r):r for r in read_data(setup.folder,'fine' if fine else 'wait') if r['face']=='base'}
    jobs=plans(valid,[0],31.25)if fine else plans(valid,range(3))
    run_jobs(jobs,('varied_fine'if fine else 'mixedpanel')+'_270101_1549',variant,4)


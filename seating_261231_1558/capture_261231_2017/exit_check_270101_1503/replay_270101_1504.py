"""Reconstruct 250 microsecond body poses near the outlet. No changes to solver or recorded scores."""
from pathlib import Path
import sys,threading
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'gentle_270101_1444'))
from curtain_270101_1458 import *
track=threading.local()
class Trace(Curtain):
    def trial(self):
        r=Monitor.trial(self)
        inside=(abs(self.q[:,:,2]+33)<np.array(self.s.radii)+4).any(axis=1)
        track.raw=dict(index=np.flatnonzero(inside),q=self.q[inside],vertices=self.s.vs[0])
        track.frames=len(self.q)
        return r
def record(spec):
    batch,row,old=spec
    i=int(row['case'])
    profile=corrected(i)[0] if catalog[i] is Narrow else original
    off=173000000 if batch=='resized'else 247000000
    face=next(x for x in screen if x.name==row['face'])
    job=(*key(row),float(row['us']),1)
    a,=try_all(job,[profile],{i:catalog[i]},off,guarded,engine=partial(Trace,face=face))
    changes={k:(str(a[k]),x)for k,x in row.items()if k not in ['toe','gap'] and (''if a[k] is None else str(a[k]))!=x}
    assert not changes,changes
    cols='case seed pose shape load rep face lower lower_s turn end success stall unresolved unsafe_command'.split()
    fields=dict(batch=batch,**{k:a[k]for k in cols},frames=track.frames,mg=1000*lib.cases[i]['mass_g'],proxy=int(bool(lib.cases[i].get('mass_proxy',True))),
        archived=int(old is not None),old_runs=old['runs']if old else '',old_span=old['span_ms']if old else '',old_open=old['open_ms']if old else '')
    return fields,track.raw
def identity(b,r):return b,r['case'],r['seed'],r['face']
if __name__=='__main__':
    past={identity(r['batch'],r):r for r in read('curtain')}
    assert len(past)==53
    jobs=[]
    for b in ['resized','pilot']:
        for r in read(b):
            old=past.get(identity(b,r))
            if old or (b=='pilot'and r['face']=='base'):jobs.append((b,r,old))
    jobs.sort(key=lambda x:(-int(x[1]['lower']),x[2]is None))
    assert sum(t[2]is not None for t in jobs)==53
    data={}
    print('Start',len(jobs),flush=True)
    with ThreadPoolExecutor(2)as pool,open(ROOT/'replay_270101_1504.csv','x')as out:
        for j,(a,d)in enumerate(pool.map(record,jobs)):
            a['event']=j
            if not j:w=csv.DictWriter(out,fieldnames=list(a));w.writeheader()
            w.writerow(a);out.flush()
            data.update({str(j)+k:v for k,v in d.items()})
            if j%20==0:print(j,a['case'],a['frames'],flush=True)
    with open(ROOT/'outlet_270101_1504.npz','xb')as f:np.savez_compressed(f,**data)

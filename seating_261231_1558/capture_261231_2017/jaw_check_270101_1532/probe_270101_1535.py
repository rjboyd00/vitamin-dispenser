"""Retrieve both jaws and all three readings at events that merit inspection."""
from actual_270101_1533 import *
from concurrent.futures import ThreadPoolExecutor
V=HERE.parent/'clearance_270101_1532'
trace=read_rows(V,'veto')
refset={a['seed']:a for a in read_rows(OUT_J,'wing')if a['arm']=='sweepV75'}
assert len(trace)==2378 and len(refset)==801
selected={x['seed']for x in trace if
  (float(x['sample_gap'])<3.5)==(x['jaw']=='True') or abs(float(x['sample_gap'])-3.5)<.005 or
  (x['reason']=='jaw')or (x['reason']=='turn'and float(x['sample_gap'])>3.325)}
def check(seedkey):
    record=refset[seedkey]
    t,r=reproduce((*key(record),float(record['us']),1))
    assert all(v==(''if r[k]is None else str(r[k]))for k,v in record.items())
    m=t.s.model
    x,_,ev,_=t.arrays
    ix=np.array([m.joint(n).qposadr[0]for n in ('gl','gr')])
    noise=t.errors[:1604].reshape(401,4)
    rows=[]
    for obs in [v for v in trace if v['seed']==seedkey]:
        h=int(obs['h']);j=h-int(obs['delay']);it=np.arange(j-2,j+1)
        p=x[it][:,ix]
        e=noise[it]
        assert np.max(abs(10.1-p.sum(axis=1)-ev[it,1]))<1e-7
        raw=t.noise[it,:2]
        assert np.allclose(e[:,:2],raw-t.cal)
        measure=p+e[:,:2]
        on=(measure>3.30).all(axis=1)
        assert (on==ev[it,3]).all() and (np.where(e[:,3]>0,1,np.where(e[:,3]<0,0,on))==ev[it,4]).all()
        static=p+(t.bias-t.cal)[None,:]
        out={k:obs[k]for k in 'case seed h check last reason jaw sample_gap'.split()}
        out.update(truth=int(p.min()>3.30),bias_only=int(static.min()>3.30),read=int(on.all()),raw=int((p+raw).min()>3.30),
            switch_fault=int(bool(np.any(e[:,3]))),weakest_mm=p.min(),difference_mm=np.max(np.abs(p[:,0]-p[:,1])),
            commanded=int(h==int(record['turn'])))
        for k in range(3):
            for side,a in enumerate('lr'):
                out[f'{a}{k}_mm']=p[k,side];out[f'{a}{k}_bias_mm']=t.bias[side]-t.cal[side]
                out[f'{a}{k}_read_mm']=measure[k,side];out[f'{a}{k}_noise_mm']=measure[k,side]-static[k,side]
            out[f'fault{k}']=e[k,3]
        rows.append(out)
    return rows
if __name__=='__main__':
    print('starts',len(selected),flush=True)
    with ThreadPoolExecutor(2)as pool,open(HERE/'probe_270101_1535.csv','x')as f:
        for k,items in enumerate(pool.map(check,sorted(selected))):
            if k==0:w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader()
            w.writerows(items);f.flush()
            if k%10==0:print(k,flush=True)

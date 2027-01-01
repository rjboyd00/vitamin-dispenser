"""Fork the identical loaded pocket at closure and change only subsequent time integration."""
from campaign_261231_1625 import *
from contextlib import closing
import csv
from concurrent.futures import ProcessPoolExecutor
lib=ct.CDLL(str(HERE.parent/'build'/'segment_261231_1636.dylib'))
piece=lib.segment
piece.argtypes=[ct.c_int]+run.argtypes
piece.restype=ct.c_int
K=mj.mjtState.mjSTATE_INTEGRATION
def segment(s,a,b):
    m=s.model;d=s.data
    i,j=round(a/s.dt),round(b/s.dt)
    every=round(.01/s.dt)
    x=np.empty((1+(j-i)//every,m.nq))
    v=np.zeros(10+2*s.n)
    code=piece(i,m._address,d._address,s.n,j,every,*s.design.drive(),x.ctypes.data,v.ctypes.data)
    if code>=0:assert code==len(x)
    return code if code<0 else 0,x[:int(v[-1])],v

def fork(task):
    c,l,r,us=task
    name='line-wing';t=1.60
    s=setup(c,name,l,r,us/1e6)
    rng=seed(c,l,r)
    cc,tr,stat=s.motion(rng,l)
    assert cc==0
    mj.mj_resetData(s.model,s.data)
    s.data.qpos[-7*s.n:]=s.launch(rng,l).ravel()
    code,q,d=segment(s,0,t)
    assert code==0 and np.array_equal(q,tr[:161])
    state=np.empty(mj.mj_stateSize(s.model,K))
    mj.mj_getState(s.model,s.data,state,K)
    prefix=f'c{c}_{l}_{r+1}_{int(us)}'
    parts={prefix+'_state':state}
    results=[]
    for h in [250.,125.,62.5,31.25]:
        target=setup(c,name,l,r,h/1e6)
        mj.mj_setState(target.model,target.data,state,K)
        err,x,v=segment(target,t,target.design.length())
        assert np.array_equal(x[0],tr[160])
        if h==us:
            assert not err and np.array_equal(x,tr[160:])
            assert np.array_equal(v[7+s.n:7+2*s.n],stat[7+s.n:7+2*s.n])
        hit=v[7+s.n:7+2*s.n]
        ids=sorted((round(float(tt),8),i+1)for i,tt in enumerate(hit)if tt>0)
        parts[prefix+'_'+str(h).replace('.','_')]=x.astype(np.float32)
        results.append(dict(case_id=c,load=l,round=r+1,seed=rng,fill_us=us,turn_us=h,
            code=err,exits=None if err else len(ids),time_s_and_id=json.dumps(ids),
            max_overlap_mm=round(v[0],5),opposing_ms=round(v[-3]*1000,5),post_peak_speed_mm_s=round(v[6],4),
            angle_deg=round(math.degrees(x[-1,target.model.joint('drum').qposadr[0]]),3),
            matched_original_bitwise=int(h==us)))
    return parts,results

if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    cases=[]
    with (HERE/'double_check_261231_1636.csv').open()as f:
        for r in csv.DictReader(f):
            if r['arm']=='line-wing' and r['double']=='True':
                cases.append((int(r['case_id']),r['load'],int(r['round'])-1,float(r['dt_us'])))
    data={};rows=[]
    with ProcessPoolExecutor(4)as pool:
        for parts,res in pool.map(fork,cases):
            data.update(parts);rows+=res
            print(res[0]['case_id'],res[0]['load'],res[0]['round'],res[0]['fill_us'],
                [(r['exits'],r['max_overlap_mm'],r['opposing_ms'],r['angle_deg']) for r in res])
    with (HERE/f'forks_{stamp}.csv').open('x') as f:
        w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
    with (HERE/f'forks_{stamp}.npz').open('xb') as f:np.savez_compressed(f,**data)
    print(stamp,len(rows))

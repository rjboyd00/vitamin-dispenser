"""Replay all commanded zero-delay reference trials of the later fixed panel."""
from replay_270101_1504 import *
from settle_270101_1450 import valid
if __name__=='__main__':
    jobs=[('wait',r,None) for r in read('wait')if r['face']=='base' and int(r['turn'])>=0]
    assert len(jobs)==176
    data={};rows=[]
    print('Start',len(jobs),flush=True)
    for _,r,_ in jobs:
        i=int(r['case']);catalog[i]=valid[i]
        del r['new_model'],r['new_pilot']
    def held(job):
        _,r,_=job
        i=int(r['case'])
        profile=corrected(i)[0]if valid[i]is Narrow else original
        a,=try_all((*key(r),float(r['us']),1),[profile],{i:valid[i]},307000000,guarded,engine=partial(Trace,face=ref))
        problems={k:(str(a[k]),x)for k,x in r.items()if (''if a[k] is None else str(a[k]))!=x}
        assert not problems,problems
        cols='case seed pose shape load rep face lower lower_s turn end success stall unresolved unsafe_command'.split()
        fields=dict(batch='wait',**{k:a[k]for k in cols},frames=track.frames,mg=1000*lib.cases[i]['mass_g'],proxy=int(bool(lib.cases[i].get('mass_proxy',True))),
           archived=0,old_runs='',old_span='',old_open='')
        return fields,track.raw
    with ThreadPoolExecutor(2)as pool:
        for j,(a,d)in enumerate(pool.map(held,jobs),start=262):
            a['event']=j;rows.append(a)
            data.update({str(j)+k:v for k,v in d.items()})
            if (j-262)%20==0:print(j,a['case'],a['frames'],flush=True)
    with open(ROOT/'timed_270101_1506.csv','x')as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with open(ROOT/'outlet_270101_1506.npz','xb')as f:np.savez_compressed(f,**data)

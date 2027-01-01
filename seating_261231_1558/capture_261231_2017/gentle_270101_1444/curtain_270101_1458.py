"""Resolve the actual projected Z spans at a hypothetical full-width counting plane. No optical calibration."""
from coupling_270101_1447 import *
class Curtain(Monitor):
    def solver(self,m,d,n,steps,stride,*args):
        # Only recording stride changes. Copy 100 Hz channel back for the original scoring path.
        size=self.s.model.nq
        div=round(.00025/self.s.dt);assert stride%div==0
        q=np.empty((steps//div+1,size))
        other=list(args)
        old=other[-6];other[-6]=q.ctypes.data
        frames=super().solver(m,d,n,steps,div,*other)
        assert frames>0
        self.q=q[:frames,-7*n:].reshape(-1,n,7)
        a=np.ascontiguousarray(q[:frames:stride//div])
        ct.memmove(old,a.ctypes.data,a.nbytes)
        st=ct.cast(other[-5],ct.POINTER(ct.c_double));st[9+2*n]=len(a)
        return len(a)
    def trial(self):
        r=super().trial()
        on=np.zeros(len(self.q),np.bool_)
        for i,v in enumerate(self.s.vs):
            p=self.q[:,i,:]
            idx=np.where(abs(p[:,2]+32)<self.s.radii[i]+.0001)[0]
            if not len(idx):continue
            a,b,c,d=p[idx,3:].T
            rot=np.column_stack((2*(b*d-a*c),2*(c*d+a*b),1-2*(b*b+c*c)))
            z=p[idx,2,None]+rot@v.T
            on[idx]|=(z.min(axis=1)<=-32)&(z.max(axis=1)>=-32)
        def runs(bits):
            t=np.diff(np.r_[0,bits.astype(int),0])
            return np.flatnonzero(t==1),np.flatnonzero(t==-1)
        js,ends=runs(on)
        assert len(js)>0
        r.update(runs=len(js),span_ms=(ends[-1]-js[0])*.25,
           occlusions_ms='|'.join(str((b-a)*.25)for a,b in zip(js,ends)),
           open_ms='|'.join(str((a-b)*.25)for a,b in zip(js[1:],ends[:-1])))
        for t in [1,2,5,10]:
            steps=4*t
            counts=[len(runs(on[j::steps])[0])for j in range(steps)]
            r[f'one_at_{t}ms']=counts.count(1)/steps
            r[f'two_at_{t}ms']=counts.count(2)/steps
            r[f'none_at_{t}ms']=counts.count(0)/steps
        return r
def replay(spec):
    batch,row=spec
    i=int(row['case']);profile=corrected(i)[0]
    assert catalog[i] is Narrow
    off=173000000 if batch=='resized'else 247000000
    face=next(x for x in screen if x.name==row['face'])
    assert not row['face'].endswith('15')
    job=(*key(row),float(row['us']),1)
    a,=try_all(job,[profile],{i:Narrow},off,guarded,engine=partial(Curtain,face=face))
    assert all((''if a[k] is None else str(a[k]))==x for k,x in row.items()if k not in ['toe','gap'])
    cols='case seed shape load rep face lower lower_s runs span_ms occlusions_ms open_ms'.split()
    return [dict(batch=batch,**{k:a[k]for k in cols+[j for j in a if '_at_'in j]})]
if __name__=='__main__':
    cases=[(b,r)for b in ['resized','pilot']for r in read(b)if int(r['lower'])>=2]
    assert len(cases)==7
    for b in ['resized','pilot']:
        ids={t['case']for k,t in cases if b==k}
        cases.extend((b,r)for r in read(b)if r['case']in ids and r['counted_one']=='True' and not r['face'].endswith('15'))
    run_batch(cases,folder/'curtain_270101_1458.csv.gz',replay,3)

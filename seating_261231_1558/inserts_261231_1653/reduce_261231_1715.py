"""Eliminate unnecessary fixed or sliding pocket sizes by refining the weakest coverage first."""
from axial_261231_1701 import *
from functools import lru_cache

class Family:
    def __init__(self,path):
        data=np.load(path)
        self.box=data['b']
        self.rows=data['hits'].T.astype(bool)
        self.allowed=set(range(len(self.box)))
        self.slide=self.box.shape[1]==2
        dims=d[:,int(self.slide):]
        self.bins=(self.box[None,:,:]>=dims[:,None,:]+.50).all(2)&(self.box[None,:,:]<dims[:,None,:]*2).all(2)
        assert np.all(~self.rows|self.bins)
        self.unknown=self.bins&~self.rows
        self.mult=self.box.prod(1)
        self.trials=0

    def check_more(self,i,candidates):
        js=np.flatnonzero(self.unknown[i]&candidates)
        if len(js):
            b=self.box[js]
            if self.slide:b=constant(i,b)
            self.trials+=len(js)
            ok=check(e[i],b,24000,26)>0
            need=np.flatnonzero(~ok)
            if len(need):ok[need]=hullcheck(i,b[need],20000,26)>0
            self.rows[i,js]=ok
            self.unknown[i,js]=False

    def reduce(self,tag):
        assert self.rows.any(1).all()
        st=time.time()
        while True:
            used=np.array(sorted(self.allowed))
            h=self.rows[:,used]
            count=h.sum(1)
            assert count.min()>0
            order=used[np.argsort(h[count==1].sum(0))]
            for j in order:
                mask=np.zeros(len(self.box),bool)
                mask[used]=True
                mask[j]=False
                single=(self.rows[:,j])&(count==1)
                idx=np.flatnonzero(single)
                if len(idx):
                    score=self.unknown[idx][:,mask].sum(1)
                    if score.min()==0:continue
                    for i in idx[np.argsort(score)]:
                        self.check_more(i,mask)
                        if not (self.rows[i]&mask).any():break
                    else:
                        self.allowed.remove(j)
                        break
                else:
                    self.allowed.remove(j)
                    break
            else:break
            print('kept',len(self.allowed),'tests',self.trials,round(time.time()-st,1),flush=True)
        p=ROOT/(tag+'_'+str(len(used))+'_'+stamp()+'.npz')
        with p.open('xb') as f:
            np.savez_compressed(f,b=self.box[used],hits=self.rows[:,used].T.astype('B'))
        print('verified feasible assignments',p.name,self.trials,round(time.time()-st,1))
if __name__=='__main__':
    for name,tag in [('slide_22_261231_1709.npz','oneaxis'),('fixed_65_261231_1709.npz','allfixed')]:
        Family(name).reduce(tag)

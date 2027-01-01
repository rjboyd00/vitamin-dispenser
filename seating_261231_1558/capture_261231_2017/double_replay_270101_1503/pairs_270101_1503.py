"""Retain complete high-rate poses, verify records against the mechanical and detector ledgers."""
import sys,csv,gzip
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
B=D.parent/'gentle_270101_1444'
sys.path.insert(0,str(B))
import curtain_270101_1458 as c
class Trace(c.Curtain):
    def solver(self,*args):
        n=super().solver(*args)
        self.full=self.q.base[:len(self.q)]
        assert self.full.shape==(len(self.q),self.s.model.nq)
        return n
    def trial(self):
        self.rec=super().trial()
        Trace.last=self
        return self.rec
def replay(i):
    batch={8178:'resized',1984:'pilot'}[i]
    r,=[r for r in c.read(batch) if r['case']==str(i) and r['face']=='base' and r['lower']=='2']
    c.Curtain=Trace
    y,=c.replay((batch,r))
    tr=Trace.last
    d,=[s for s in c.read('curtain') if s['seed']==r['seed'] and s['face']==r['face']]
    assert set(y)==set(d) and all(str(v)==d[k] for k,v in y.items())
    assert float(r['toe'])==c.corrected(i)[1] and float(r['gap'])==c.corrected(i)[2]
    assert np.array_equal(tr.full[::40],tr.arrays[0][:len(tr.full[::40])])
    tr.row=r
    print(i,r['seed'],r['pose'],len(r),len(y),tr.full.shape,'turn',r['turn'],'jaw',r['gap_turn'],'pocket',tr.s.pocket)
    return tr
if __name__=='__main__':
    for i in (8178,1984):
        s=replay(i)
        for k in s.row['lower_ids'].split('|'):
            a=s.q[:,int(k)]
            print(k,np.ptp(s.s.vs[int(k)],axis=0))
            for ax,t in [(1,-21.675),(1,-12.675),(1,-12.375),(1,-10),(2,22),(2,-32)]:
                n=np.flatnonzero(np.diff((a[:,ax]>t).astype(int)))+1;print(ax,t,n[:8]/4)
            for ms in [int(s.row['seen'])*10,910,1030,1100,1330,1480,1710,1860,2000]:
                if ms<=int(s.row['turn'])*10:print(ms,*np.round(a[ms*4,:3],2),'gap',round(10.1-2*s.full[ms*4,5],2))

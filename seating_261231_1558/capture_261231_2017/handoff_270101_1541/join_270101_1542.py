"""Compare the original bank with the reduced bank, leaving or removing the entry step."""
from rebuild_270101_1541 import *
@dataclass(frozen=True)
class Flush(Bank):
    rise_per_mm:float=.50
    def apply(self,s):
        super().apply(s)
        assert self.foot==1.8 and self.rise_per_mm==.50
        for idx,sign in [(94,-1),(101,1)]:
            el=ET.fromstring(s.assets[idx])
            v=np.fromstring(el.attrib['vertex'],sep=' ').reshape(-1,3)
            assert len(v)==8 and all(v[:,0]*sign>0)
            top=v[:,2]>23.41
            x=np.abs(v[top,0]);y=v[top,1]
            old=27.20+1.90*(y+21.675)/5.475+1.2*(x-self.foot)
            assert top.sum()==4 and np.allclose(old,v[top,2])
            v[top,2]=old-(1.2-self.rise_per_mm)*(x-self.foot)
            assert np.allclose(v[top,2]-1.90*(y+21.675)/5.475,27.20+.5*(x-1.8))
            assert np.isclose(v[top,2].min()-23.40,2.825)
            el.set('vertex',vec(v));s.assets[idx]=ET.tostring(el,encoding='unicode')
flush=Flush('flush')
if __name__=='__main__':
    jobs=plans(group17,range(2),31.25)
    np.random.default_rng(34338).shuffle(jobs)
    def trial(job):return compare(job,[baseline,shallow,flush],591000000,impl=Motion)
    run_batch(jobs,D/'fresh_270101_1542.csv.gz',trial,4)

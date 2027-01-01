"""Create matched illustrative replays of a rescue and a newly introduced stall."""
from axial_261229_1826 import batch
from metrics_261229_1828 import ROOT,Dataset
import numpy as np

if __name__=='__main__':
    screen=Dataset(next((ROOT/'results').glob('screen_*')))
    for seed,names in [(329,['mid_fixed','mid_sync']),(340,['short_fixed','short_late'])]:
        d=batch([screen.variants[v] for v in names],[seed],1,'example'+str(seed),1,True)
        new=Dataset(d)
        initial=None
        for k in names:
            assert new.by[k][seed]==screen.by[k][seed],(k,seed)
            f=next(d.glob(k+'_*.npz'))
            with np.load(f) as z:
                assert np.max(np.abs(np.linalg.norm(z['axis'],axis=2)-1))<1e-6
                assert (z['xyz'][:,:,2].min(axis=0)<-32).sum()==int(new.by[k][seed][0]['drops'])
                p=np.concatenate([z['xyz'][0],z['axis'][0]],axis=1)
                if initial is not None: assert np.array_equal(p,initial)
                initial=p

"""Add two pocket fences while retaining the shield and fork supports. Optional longer tips on narrow kits."""
from interlock_270101_1229 import *
from spacer_270101_1212 import HARDWARE
from fingers_270101_1231 import run_job
import re
class Narrow(Study):
    extension=0.
    def track(self):
        super().track()
        b,h,f=self.pocket
        h=float(self.cases[0]['width_mm'])/2+.525
        assert h<=3.68 and f>14.4 and self.variant=='shelf'
        idx,=[k for k,o in enumerate(self.mechanism) if 'name="drum"' in o]
        walls=[]
        for j,sg in enumerate([-1,1]):
            walls.append(self.hull([[sg*x,y,z]for x in (h,4.58)for y in (-12.20,self.face)for z in (f,21.28)]))
            if self.extension:
                q,=[o for o in HARDWARE['stock_fork'] if o['move']==5+j]
                v=np.array(q['vertices'])
                v[abs(v[:,0])<8,0]-=sg*self.extension
                pos,=[k for k,item in enumerate(self.mechanism) if 'name="g'+'lr'[j]+'"' in item]
                g,num=re.subn(r'<geom type="mesh" mesh="m[0-9]+"/>',self.hull(v),self.mechanism[pos])
                assert num==1
                self.mechanism[pos]=g
        self.mechanism[idx]=self.mechanism[idx].replace('</body>',''.join(walls)+'</body>')
        self.pocket=(b,h,f)
class Lips(Narrow):
    extension=.85

def compare(job):
    rows=run_job(job,[Narrow,Lips],[signal])
    for r in rows:
        r['tip_gap_mm']='' if r['gap_turn']=='' else float(r['gap_turn'])-(1.70 if r['hardware']=='Lips' else 0.)
    return rows
if __name__=='__main__':
    ids=[i for i in PANEL if active(i) and lib.cases[i]['width_mm']<=6.31]
    assert len(ids)==11
    batch([(i,l,r,62.5,1)for i in ids for l in ('pile','last2','solo')for r in range(4)],
         'narrow_270101_1235.csv.gz',compare,3)

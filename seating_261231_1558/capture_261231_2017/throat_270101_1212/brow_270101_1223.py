"""Exploratory vertical limits at the V exit. Same launches and end insert."""
from check_270101_1217 import *
class Brow(Study):
    def track(self):
        style=self.variant
        self.variant='shelf'
        super().track()
        self.variant=style
        # Align thickness with the ramp normal. Compute exact vertex limits above both banks.
        v=self.vs[0]
        k=3.2/9.
        z=v[:,1]*math.hypot(1.,k)
        bank=1.2*np.maximum(0,np.abs(v[:,0])-1.8)
        clearance=z.max()-(z-bank).min()
        extra={'tight':.65,'loose':1.60,'long':.65}[style]
        h=max(3.60,clearance+extra)  # stay above both V banks even for thin pills
        y0,y1=-21.675,-12.675
        assert h>3.24 and h+27.2<43.70 and h+24<41.72
        upstream=min(42.90,27.2+h+4)
        pts=[(y0,upstream),(y1,24+h),(y1,41.7272),(y0,43.7072)]
        self.static.append(self.hull([[x,y,z]for x in [-4.50,4.50]for y,z in pts]))
        if style=='long':
            assert self.face>y1+3.
            self.static.append(box((0,y1+1.5,25+h),(4.50,1.5,1)))
        log.heights.append(h)

def worker(job):
    log.rows=[];log.heights=[]
    rows=trial(job,Brow,('tight','loose','long'))
    for r,h,extra in zip(rows,log.heights,log.rows,strict=True):r.update(exit_height_mm=h,**extra)
    return rows
if __name__=='__main__':
    jobs=[(i,l,r,62.5)for i in PANEL if active(i)for l in ('pile','last2','solo')for r in range(4)]
    jobs+=[(i,l,r,62.5)for i in (2074,9013)for l in ('pile','last2')for r in range(4,24)]
    for i in PANEL:
        if active(i):
            log.heights=[]
            for arm in ('tight','loose','long'):Brow(i,'solo',arm,62.5)
            print(i,log.heights)
    batch(jobs,'brow_270101_1223.csv.gz',worker,6)

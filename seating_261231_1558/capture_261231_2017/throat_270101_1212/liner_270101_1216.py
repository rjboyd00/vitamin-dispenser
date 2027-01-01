"""Ideal rigid rotor add-ons. Keep shaft, inertia, stock jaws, hopper, and feed settings common."""
from screen_270101_1215 import *
ARMS=('end','shelf','guides','inside')
class Insert(Block):
    def track(self):
        arm=self.variant
        if arm=='inside':
            self.variant='stock'
        super().track()
        self.variant=arm
        if arm not in ARMS:return
        r=self.cases[0]
        floor=math.sqrt(21.8**2-4.58**2)-float(r['thickness_mm'])-.55
        if arm=='end' or floor<14.4:floor=12.95
        h=float(r['width_mm'])/2+.525
        if arm not in ('guides','inside') or h>4.58-.90 or floor<=14.4:h=4.80
        a=-12.20
        b=self.face
        assert a<b<12.375
        rot=[]
        def prism(y1,y2,poly):
            assert all(x*x+z*z<=21.81**2 for x,z in poly)
            assert all(abs(x)<=min(4.8,z-9.595) for x,z in poly)
            rot.append(self.hull([[x,y,z]for x,z in poly for y in (y1,y2)]))
        lower=[(x*s,z) for s in (-1,1)for x,z in [(3.15,12.95),(4.58,14.40)]]
        prism(b,12.375,lower+[(s*x,z) for s in (-1,1) for x,z in [(4.58,21.28),(2.,21.70)]]+[(0,21.80)])
        if floor>12.95:
            prism(a,b,lower+[(-4.58,floor),(4.58,floor)])
        if h<4.80:
            for s in (1,-1):prism(a,b,[(s*x,z) for x in (h,4.58)for z in (floor,21.28)])
        j,=[k for k,x in enumerate(self.mechanism) if 'name="drum"' in x]
        self.mechanism[j]=self.mechanism[j].replace('</body>',''.join(rot)+'</body>')
        self.pocket=(b+12.375,h,floor)

def test(args):
    i=args[0]
    return trial(args,Insert,ARMS)

if __name__=='__main__':
    for us in [125,62.5]:
        batch([(i,l,r,us)for l in ('pile','last2','solo')for i in PANEL if active(i) for r in range(4)],
             f'insert_{int(us*10)}_270101_1216.csv.gz',test,6)

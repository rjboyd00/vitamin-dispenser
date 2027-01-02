"""Conservative occupied volume of the rigid cup after removing the L guard and unlocking the slide."""
from station_270101_1621 import *
from scipy.spatial import ConvexHull
def test(machine):
    fixed=[];move=None
    for p in machine.parts:
        if p.key in ('guard_side_1','guard_access_panel','switch_tongue','fit_guard_2','fit_guard_3','fit_guard_12'):continue
        if p.key=='fit_guard_1':
            move=p.shape;continue
        fixed.append(p)
    def intersect(s,parts):
        hits=[]
        for item in parts:
            lo,hi=limits(s);mn,mx=limits(item.shape)
            if np.any(np.minimum(hi,mx)-np.maximum(lo,mn)<1.e-5):continue
            v=s.intersect(item.shape).Volume()
            if v>1e-5:hits.append([item.key,v])
        return hits
    assert move is not None
    # Use exact cup outside corners, including the empty interior, to bound any contact.
    raised=box((-19.6,19.6),(-24.6,24.6),(-61,-33.5))
    across=box((-19.6,83.6),(-24.6,24.6),(-59.5,-33.5))
    fixed.append(Part('retracted_latch',move.translate((0,-60,0)),'',''))
    a=intersect(raised,fixed);b=intersect(across,fixed)
    clearance=min(across.distance(p.shape)for p in fixed if p.group=='ir')
    return dict(vertical=a,across=b,ir_clearance_mm=clearance)
if __name__=='__main__':
    report=test(Station());print(report)
    with (ROOT/'withdraw_270101_1626.json').open('x')as f:json.dump(report,f,indent=1)

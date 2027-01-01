"""Nominal solid interference checks for the two reference families, in mm.

Run next to rocker_261229_1549.py. This is a prescribed path, not a dynamics
solver. Keep the follower steady while moving the lever. Refeed at home.
"""
from itertools import combinations
from pathlib import Path
from datetime import datetime
import json
import numpy as np
from rocker_261229_1549 import SIZES, Head, Magazine, drive_pin

tests=0
def check(group,other=None):
    global tests
    links=(combinations(group.items(),2) if other is None else
           ((a,b) for a in group.items() for b in other.items()))
    for (i,p),(j,q) in links:
        tests+=1
        a,b=p.bounding_box(),q.bounding_box()
        if any(a[k]>=b[k+3] or b[k]>=a[k+3] for k in range(3)):
            continue
        common=(p^q).volume()
        if common>1e-5:
            raise ValueError(f'{i} against {j}: {common:.6f} cubic mm')


def test():
    h=Head()
    fixed=h.fixed()|h.hardware()
    check(fixed)
    base=(h.cap(),h.slide())
    frames=[]
    for i,f in enumerate(np.linspace(0,1,101)):
        frame=h.at(f,base)
        check(frame)
        check(frame,fixed)
        frames.append((h.motion(f)[1],frame))
    out=[]
    for spec in SIZES:
        d=spec.diameter
        for n in (3,7):
            m=Magazine(spec,n)
            tube={'magazine':m.tube()}
            check(tube,fixed)
            # Remove both magazine bolts before sliding the empty magazine up.
            mount_open={k:a for k,a in fixed.items() if k not in ("bolt2","bolt3")}
            for shift in np.linspace(0,m.length+3,41):
                check({'inserting':tube['magazine'].translate((0,0,-shift))},mount_open|frames[0][1])
            for pos in np.linspace(-m.length-1,-8.05,101):
                check({'follower':m.follower().translate((0,0,pos))},tube|fixed|frames[0][1])
            for dummy in (False,True):
                items=m.stack(dummies=dummy)
                check(items)
                check(items,tube|fixed)
                top=items.pop('test0')
                for dx,moving in frames:
                    # Round pin is a conservative envelope for the printed flat.
                    check(moving,tube|items)
                    p=top.translate((max(0,dx-7.6+d/2),0,0))
                    check({'top':p},moving|tube|fixed|{'second':items['test1']})
                for fraction in np.linspace(0,1,21):
                    shift=d*fraction
                    check({key:s.translate((0,0,shift)) for key,s in items.items()},
                          frames[0][1]|tube|fixed)
            out.append(dict(size=spec.name,count=n,bore=spec.lane,gate=spec.gate,
                            body_length=round(m.length-.35,2),stroke=18,overtravel=2.4,
                            follower_clearance_per_side=[.48,.52],
                            nominal_next_center_below_sill_mm=round(7.55+d/2-spec.gate,3)))
            print('Pass',spec.name,n,flush=True)
    return dict(method='101 poses from closed to open. Centered stack held fixed. Top piece translates with the slide after contact. Reload checked separately at home. Round pin envelope. Nominal geometry only.',
                parts='Both full spherocylinder envelopes and beveled through-bored dummies',
                limits='No dynamics, gravity, friction, compliance, off-axis conditions, print effects, elastic path or force analysis. No physical validation.',
                pair_tests_including_bounds=tests,intersection_threshold_mm3=.00001,
                positive_interferences_over_threshold=0,variants=out)

if __name__=='__main__':
    report=test()
    path=Path('clearances_'+datetime.now().strftime('%y%m%d_%H%M')+'.json')
    with path.open('x') as stream:
        json.dump(report,stream,indent=2)
    print(path.resolve())

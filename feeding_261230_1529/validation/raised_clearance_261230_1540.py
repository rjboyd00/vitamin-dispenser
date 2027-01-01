"""Verify fixed plane and positive modeled rigid-part separation in the raised path."""
from clearance_261230_1535 import *
names=list(cases)[list(cases).index('raise12'):list(cases).index('raise_wide')+1]
if __name__=='__main__':
    measured={}
    for name in names:
        for drum in ('H22','H24'):
            fingers=[s for s in shape(name,drum) if s['role']=='finger']
            width=2*min(abs(v[0]) for f in fingers for v in f['vertices'])
            expected=int(name[5:])/10 if name[5:].isdigit() else 2.8
            assert abs(width-expected)<1e-8
            measured[(name,drum)]=width
            if name[5:].isdigit():
                reference=[s for s in shape('raise28',drum) if s['role']=='finger']
                assert len(fingers)==len(reference)
                for f,g in zip(fingers,reference):
                    # Same heights at both outer endpoints and same lateral slopes imply
                    # the tread planes agree over the common area.
                    assert np.allclose(np.asarray(f['vertices'])[5::2],np.asarray(g['vertices'])[5::2],rtol=0,atol=1e-9)
                assert cases[name].bank==cases['raise28'].bank
    rows,other=survey(names)
    assert not other,other
    for row in rows:row.update(slot_mm=measured[(row['design'],row['drum'])])
    path=HERE/datetime.now().strftime('raised_checks_%y%m%d_%H%M.csv')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(path,sum(r['separated'] for r in rows),min(r['min_positive_axis_gap_mm'] for r in rows))

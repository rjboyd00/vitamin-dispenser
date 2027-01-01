"""Check the fixed-width slot study separately from the earlier catalog."""
from clearance_261230_1535 import *
names=list(cases)[list(cases).index('mm12'):list(cases).index('rake')+1]
if __name__=='__main__':
    measured={}
    for name in names:
        for drum in ('H22','H24'):
            fingers=[s for s in shape(name,drum) if s['role']=='finger']
            width=2*min(abs(v[0]) for f in fingers for v in f['vertices'])
            expected=int(name[2:])/10 if name.startswith('mm') else 4.4
            assert abs(width-expected)<1e-8
            measured[(name,drum)]=width
    rows,other=survey(names)
    assert not other
    for row in rows:row.update(slot_mm=measured[(row['design'],row['drum'])])
    path=HERE/datetime.now().strftime('slot_checks_%y%m%d_%H%M.csv')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(path,sum(r['separated'] for r in rows),min(r['min_positive_axis_gap_mm'] for r in rows))

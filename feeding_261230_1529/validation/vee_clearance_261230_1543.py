"""Check rigid-part interference for the close-fitting mouth geometries."""
from clearance_261230_1535 import *
def check(names):
    rows,other=survey(names)
    tag=datetime.now().strftime('%y%m%d_%H%M')
    for label,parts in [('vee_bounds',rows),('vee_intersections',other)]:
        if not parts:continue
        path=HERE/f'{label}_{tag}.csv'
        with path.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(parts[0]));w.writeheader();w.writerows(parts)
        print(path,len(parts))
    if rows:
        print('groups',Counter((g['role']) for g in rows))
        print('comparisons',sum(r['comparisons'] for r in rows),min(g['min_positive_axis_gap_mm'] for g in rows))
        print('other',Counter((r['role'],r['other_role'],r['status']) for r in other))
        print('affected',sorted(set(r['design'] for r in other)))
if __name__=='__main__':check([k for k in cases if k.startswith(('vslow','vfast'))])

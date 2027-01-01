"""Merge matched runs, preserving raw counts and documenting every near-wall recheck."""
import csv,collections,statistics
from pathlib import Path
D=Path(__file__).resolve().parent
base=list(csv.DictReader(open(D/'catches_270101_1245.csv')))
extra=list(csv.DictReader(open(D/'insertion_270101_1247.csv')))
key=lambda q:(q['pose'],q['scenario'])
recheck={key(q):q for q in extra}
assert len(base)==460
for r in base:
    r['strict_caught']=r['caught']
    if r['scenario']!='free' and int(r['floor_hits'])>int(r['caught']):
        s=recheck[key(r)]
        assert all(s[k]==r[k] for k in ['exit_s','impact_s','rise_mm','solver_code','matched'])
        assert float(s['wall_floor_margin_mm'])>-.001
        r.update(s)
        r['rechecked']=1
    else:r['rechecked']=0
with open(D/'reviewed_270101_1248.csv','w') as out:
    writer=csv.DictWriter(out,fieldnames=[*base[0],'wall_floor_margin_mm']);writer.writeheader();writer.writerows(base)
for name in ['free','soft','hard','partial','deep','lifted','shorter','no_release']:
    rows=[r for r in (base if name in ("soft","hard","partial","deep") else extra) if r['scenario']==name] if name!='free' else base[::5]
    if name=='no_release':rows=[r for r in extra if r['prior_exits']=='0']
    print(name,len(rows),{k:sum(int(q[k]) for q in rows) for k in ['released','caught','stable','late','matched','solver_code','throat_exits','com_above_rim_after_floor']},'max rise',max([float(q['rise_mm']) for q in rows if q['rise_mm']] or [0]),'overlap',max([float(q['cup_overlap_mm']) for q in rows] or [0]))
    if name=='no_release':print([(q['case'],q['load'],q['rep'],q['exit_s']) for q in rows if q['released']!='0'])

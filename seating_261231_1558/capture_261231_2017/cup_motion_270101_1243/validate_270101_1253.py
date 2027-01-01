"""Cross-check denominators, prefixes, and corrections against independent ledgers."""
from pathlib import Path
import csv,collections
D=Path(__file__).resolve().parent
def read(prefix):
    return list(csv.DictReader(next(D.glob(prefix+'_*.csv')).open()))
def report(data):
    assert all(r['solver_code']=='0' and r['matched']=='1' for r in data)
    assert all(float(v)<=float(q["end_s"])-.65+1e-8 for q in data for v in q["exit_s"].split("|") if v)
    print(*[sum(int(q[k]) for q in data) for k in ('released','throat_exits','caught','stable','late')],max(float(q['rise_mm'] or 0)for q in data),max(float(q['cup_overlap_mm'] or 0)for q in data),collections.Counter(q['shape'] for q in data if q['caught']!=q['stable']))
review=read('reviewed')
assert len(review)==460 and len(set(r['pose'] for r in review))==92
assert sum(int(q['rechecked'])for q in review)==6
for name in ('free','soft','hard','deep','partial'):
    rows=[r for r in review if r['scenario']==name]
    print(name,len(rows),end=' ');report(rows)
extra=read('insertion')
for name in ('lifted','free'):
    rows=[r for r in extra if r['scenario']==name]
    print(name,len(rows),end=' ');report(rows)
corners=[q for q in read('corners') if q['scenario']!='free']
assert len(corners)==48;print('corners',len(corners),end=' ');report(corners)
rows=[q for q in read('stiffness') if q['scenario']=='shorter']
assert len(rows)==92;print('short',len(rows),end=' ');report(rows)

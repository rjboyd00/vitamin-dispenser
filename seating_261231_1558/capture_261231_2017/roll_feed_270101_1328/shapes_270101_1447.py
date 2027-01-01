"""Reconcile model, load, and paired tables, then produce counts by shape."""
from ledger_270101_1445 import HERE,METRICS,split
import csv
def load(stem):
    with (HERE/f'{stem}_270101_1445.csv').open()as f:return list(csv.DictReader(f))
overall=load('outcomes')
models=load('models')
loads=load('loads')
paired=load('paired')
data=[]
for r in overall:
    select=lambda items:[s for s in items if (s['group'],s['arm'])==(r['group'],r['arm'])]
    for ts in (select(models),select(loads)):
        assert all(int(r[k])==sum(int(s[k])for s in ts)for k in ['n']+METRICS)
    for shape,rows in sorted(split(select(models),'shape').items()):
        data.append(dict(group=r['group'],arm=r['arm'],shape=shape,models=len(rows),
            **{k:sum(int(row[k])for row in rows)for k in ['n']+METRICS}))
    for q in paired:
        if q['group']==r['group']and q['before']==r['arm']:
            assert q['old']==r[q['measure']]
            assert int(q['gains'])-int(q['losses'])==int(q['new'])-int(q['old'])
            assert abs(100*(int(q['new'])-int(q['old']))/int(q['n'])-float(q['delta_pp']))<.00051
with (HERE/'shapes_270101_1447.csv').open('x')as f:
    w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
print('verified',len(overall),len(data))

"""Check offsets against the completed dynamic run, and recompute the full archived ledger."""
from ports_270101_1317 import *
rows=read_trials()
pair=crosscheck(rows)
assert pair=='all 864 matched'
data,summary=check(rows)
for title,records in [('trial',data),('bounds',summary)]:
    with (HERE/f'{title}_{STAMP}.csv').open()as f:old=list(csv.DictReader(f))
    assert len(old)==len(records)
    for left,right in zip(old,records):assert all(left[k]==str(v)for k,v in right.items())
out=dict(calibration=pair,fields=['seed','case','load','rep','pose','dx','dz','stress'],ledgers_match=True)
with (HERE/'verified_270101_1318.json').open('x')as f:json.dump(out,f,indent=2)
print(out)

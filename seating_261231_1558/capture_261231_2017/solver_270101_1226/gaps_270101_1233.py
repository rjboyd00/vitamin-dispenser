"""Measure the prescribed rail end-to-wall gap at the start of each aborted integration step."""
from pathlib import Path
import math
import csv
folder=Path(__file__).resolve().parent

def measure(row):
    us=float(row['us'])
    t=float(row['t_end'])-us*1e-6
    first=row['top_pair'].split(' ')[0]
    opp=row['opp']
    tooth=first if first.startswith(('L','R')) else opp
    rear=first=='rear' or tooth in ('L0','R0','R1','R2')
    assert rear or tooth in ('L7','R8')
    s=1 if rear else -1
    p=36*math.pi*t+(math.pi if tooth.startswith('R') else 0)
    # Centers of axial travel. Tooth R1 and R2 are referenced to their vertical rear faces.
    extra={'R1':4.25859375,'R2':9.93671875}.get(tooth,0.)
    gap=3.05+s*2.7*math.sin(p)+extra
    rate=s*2.7*36*math.pi*math.cos(p)
    return dict(case=row['case'],load=row['load'],rep=row['rep'],arm=row['arm'],us=us,pose=row['pose'],
                step_s=round(t,9),tooth=tooth,location='rear' if rear else 'bridge',
                opposed=bool(opp),normal_cosine=row['cos'],axial_mm=round(gap,5) if tooth else '',rate_mm_s=round(rate,3) if tooth else '')

if __name__=='__main__':
    with open(folder/'aborts_270101_1229.csv') as f:
        rows=list(map(measure,csv.DictReader(f)))
    assert len(rows)==101 and sum(x['opposed'] for x in rows)==97
    assert all(r['rate_mm_s']<0 for r in rows if r['opposed'])
    with open(folder/'gaps_270101_1233.csv','x') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


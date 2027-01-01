"""Matched partial insertion in the physical pull direction. Additional withheld-release observation."""
from catches_270101_1245 import *
from collections import Counter
cases=[r for r in csv.DictReader(gzip.open(B/'screen_270101_1229.csv.gz','rt')) if r['arm']=='signal' and int(r['solver_code'])==0]
key=lambda r:(int(r['case']),r['load'],int(r['rep']))
priority=[(7962,'pile',3),(9013,'pile',2),(2074,'solo',0),(12567,'solo',2),(12717,'last2',1),(12332,'solo',0)]
archive=list(csv.DictReader(open(D/'catches_270101_1245.csv')))
rechecks={key(r) for r in archive if r['scenario'] in ('soft','hard','deep','partial') and int(r['floor_hits'])>int(r['caught'])}
def shift(r):
    settings={k:variants[k] for k in ['free']}
    if key(r) in rechecks:
        settings.update({q['scenario']:variants[q['scenario']] for q in archive if q['scenario']!='free' and key(q)==key(r) and int(q['floor_hits'])>int(q['caught'])})
    if int(r['exits']):
        settings.update(lifted=(18,0,56.5,.7))
        if key(r) in priority:settings.update(shorter=(0,0,58,.7))
    return trial(r,settings,'270101_1247','shift')
def order(r):
    k=key(r)
    if k in priority:return priority.index(k)
    if k in rechecks:return 9
    if r['outcome']=='stairs':return 10
    if int(r['exits']):return 11
    return 12
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool,open(D/'insertion_270101_1247.csv','w') as out:
        writer=None
        for rows in pool.map(shift,sorted(cases,key=order)):
            if not writer:
                writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader()
            writer.writerows(rows);out.flush()

"""Exploratory inventory intervention. Retain the seven lowest centers without resettling."""
from verification_261231_0109 import *
def low(p):
    ids=sorted(sorted(range(len(p['q'])),key=lambda i:p['q'][i][2])[:7])
    q=[p['q'][i] for i in ids]
    return dict(p,q=q,parent=p['signature'],signature=hashlib.sha256(json.dumps(q).encode()).hexdigest())
LIGHT=[low(p) for p in NEW]
assert len({p['signature'] for p in LIGHT+PACK})==216
if __name__=='__main__':batch('reduced',jobs([SYNC,CAND],LIGHT,OFF,12.5,5),workers=5)

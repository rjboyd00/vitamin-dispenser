"""Candidate selection uses the ten preliminary fills only. Prefer a single change if tied."""
from profiles_261229_2304 import DATA,MODES,ROOT,model
import csv
def clean(r):return r['status']=='complete' and r['drops']=='1' and int(r['pinch_ms'])<10
def screen():
    return list(csv.DictReader(sorted((ROOT/'results').glob('screen_*/cycles*.csv'))[0].open()))
def choose():
    rs=screen()
    assert len(rs)==320 and all(not r['warnings'] for r in rs)
    sel={}
    for pill in DATA:
        def rank(m):
            cases=[r for r in rs if r['pill']==pill and r['design']==m]
            assert len(cases)==10
            return (sum(map(clean,cases)), -sum(int(r['drops'])>1 for r in cases),
                    -sum(int(r['pinch_ms'])>=10 for r in cases),-MODES.index(m))
        sel[pill]=max(MODES[1:],key=rank)
    return sel
if __name__=='__main__':print(choose())

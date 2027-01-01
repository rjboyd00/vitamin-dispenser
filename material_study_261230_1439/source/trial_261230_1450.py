"""Repeat a stored start with a new contact law. Writes only to the custom folder."""
from compare_261230_1443 import *
import argparse

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pill',choices=sorted(DATA['configs'][BASE]),default='size00')
    ap.add_argument('--seed',type=int,default=97505,choices=range(97501,97517))
    ap.add_argument('--zones',default='678',help='Digits from the section drawing. The drum uses 678.')
    ap.add_argument('--rebound',type=float,default=.40)
    ap.add_argument('--slide',type=float,default=.25)
    ap.add_argument('--rolling',type=float,default=.008)
    ap.add_argument('--stiffness',type=float,default=4000,help='Effective normal stiffness in N/m')
    ap.add_argument('--us',type=float,default=12.5,choices=(5,12.5,25))
    ap.add_argument('--cycles',type=int,default=2,choices=range(1,6))
    x=ap.parse_args()
    if not set(x.zones)<=set(ALL) or not x.zones:ap.error('Select at least one zone, from 1 through 8.')
    if not (.136<x.rebound<=1 and 0<=x.slide<=2 and 0<=x.rolling<=.2 and 1000<=x.stiffness<=16000):
        ap.error('Expected 0.136 < rebound <= 1, sliding 0–2, rolling 0–0.2, and stiffness 1000–16000 N/m. Check step sensitivity for a new law.')
    pack,=[p for p in PACKS if p['pill']==x.pill and p['seed']==x.seed]
    arms=dict(reference=Setting(),candidate=setting(x.zones,(x.rebound,x.slide,x.stiffness,x.rolling)))
    if not BIN.exists():build()
    rows=[]
    for task in trials(arms,[pack],[x.us],x.cycles):
        for r in run(task):
            print(f"{r['case']:10} turn {r['turn']}   {r['status']:8}  exits {r['drops']}  opposing load {r['pinch_ms']:.2f} ms")
            rows.append(r)
    d=ROOT/'custom'
    d.mkdir(exist_ok=True)
    path=d/f'trial_{stamp()}.csv'
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(path)
if __name__=='__main__':main()

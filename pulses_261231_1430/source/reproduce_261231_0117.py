"""Rebuild the contact solver, check sample runs, or repeat the four-design comparison."""
import argparse
from verification_261231_0109 import *
from port_261231_0112 import WIDE
from partial_261231_0112 import LIGHT
def compare_recorded():
    tasks=[('verify',a,NEW[0]) for a in FINALISTS]+[('outlet',WIDE,NEW[1]),('reduced',CAND,LIGHT[1])]
    checked=0
    for tag,arm,pack in tasks:
        reference=[t for t in records(tag) if t['design']==arm and t['signature']==pack['signature']]
        actual=run((arm,pack,OFF,12.5,5))
        if len(actual)!=len(reference):raise ValueError((arm,'turn count',len(actual),len(reference)))
        for a,b in zip(actual,reference):
            mismatch=[k for k in b if str(a[k])!=b[k]]
            if mismatch:raise ValueError((arm,a['turn'],mismatch[:5],'Check compiler and numeric environment'))
            checked+=1
    print(f'{checked} turns from {len(tasks)} starts matched all archived fields.')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeat',action='store_true',help='Repeat all 288 primary starts after the check.')
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    build()
    compare_recorded()
    if args.repeat:batch('replication',jobs(FINALISTS,NEW,OFF,12.5,5),workers=args.workers)

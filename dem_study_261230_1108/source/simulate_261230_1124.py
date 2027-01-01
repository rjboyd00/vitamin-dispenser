"""Run one existing design with editable contact hypotheses. The default is the matched movie example."""
import argparse
from dataclasses import asdict
import json
from model_261230_1112 import ROOT,stamp,PACKS,run
from confirmation_261230_1114 import fresh
from separate_261230_1120 import compile_split,Separate

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--design',default='G140-L04',choices=['G140-L04','G140','low','low-L04'])
    p.add_argument('--pill',default='size00')
    p.add_argument('--seed',type=int,default=97513)
    p.add_argument('--wall-slide',type=float,default=.30)
    p.add_argument('--pair-slide',type=float,default=.30)
    p.add_argument('--roll',type=float,default=.008)
    p.add_argument('--wall-rebound',type=float,default=.65)
    p.add_argument('--pair-rebound',type=float,default=.65)
    p.add_argument('--steps',nargs='+',type=float,default=[25.,12.5],choices=[50.,25.,12.5,5.])
    args=p.parse_args()
    if any(not .14<x<1 for x in (args.wall_rebound,args.pair_rebound)):p.error('rebound must be between 0.14 and 1 (exclusive) for this damping map')
    if not (0<=args.wall_slide<=1 and 0<=args.pair_slide<=1 and 0<=args.roll<=.1):p.error('check friction ranges')
    matches=[x for x in PACKS+fresh() if x['pill']==args.pill and x['seed']==args.seed]
    if not matches:p.error('no matching saved start. See input/fresh and input/benchmark.')
    compile_split()
    out=[]
    for u in args.steps:
        s=Separate(us=u,wall=args.wall_slide,pair=args.pair_slide,roll=args.roll,
                   rebound=args.wall_rebound,capsule_e=args.pair_rebound)
        rows=run((args.design,matches[0],'custom',s))
        out.extend(rows)
        print(u,'microseconds',[(x['status'],x['drops'],x['pinch_ms']) for x in rows])
    folder=ROOT/'custom';folder.mkdir(exist_ok=True)
    path=folder/f'trial_{stamp()}.json'
    with path.open('x') as f:json.dump(out,f,indent=2,allow_nan=False)
    print(path)
if __name__=='__main__':main()

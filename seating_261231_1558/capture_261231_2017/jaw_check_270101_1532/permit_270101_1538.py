"""Candidate final jaw veto over calibrated light fractions. Diagnostic only. No hardware output."""
from dataclasses import dataclass
from math import asin,pi,sqrt,isfinite
from itertools import product
from pathlib import Path
import csv
P=Path(__file__).resolve().parent

@dataclass
class JawWitness:
    armed:bool=False
    fault:bool=False
    count:int=0
    def start(self,open_reference,challenge_valid):
        if self.armed or len(open_reference)!=2 or not challenge_valid or not all(0<=u<.10 for u in open_reference):
            self.fault=True
        self.armed=True
    def see(self,light,healthy):
        if not self.armed or not healthy or len(light)!=2 or not all(isfinite(x) and 0<=x<=1 for x in light):
            self.fault=True
        self.count=self.count+1 if not self.fault and all(.50<x<.95 for x in light) else 0
    def permit(self,existing_gate,isolated_light,healthy,age_ms):
        # Include a fourth near-turn check, independent of the existing jaw pickup.
        previous=self.count
        self.see(isolated_light,healthy)
        return bool(previous>=3 and self.count>previous and 0<=age_ms<=1. and existing_gate)

def reading(q,dx,bias):
    x=max(-1,min(1,(q-3.35+dx)/.15))
    return max(0,min(1,.5+(asin(x)+x*sqrt(1-x*x))/pi+bias))
def check(q,mode,dx,bias):
    a=JawWitness();a.start((0.,0.),mode!='selftest')
    value=(reading(q,dx,bias),reading(3.4,0,0))
    if mode=='frozen_mid':value=(.70,value[1])
    if mode=='overrange':value=(1.,value[1])
    for k in range(3):a.see(value,mode!='missing'or k!=1)
    now=value if mode!='rebound'else (reading(3.28,dx,bias),value[1])
    return int(a.permit(mode!='old_veto',now,True,1.01 if mode=='stale'else 1.))
if __name__=='__main__':
    rows=[]
    for mode in ['nominal','selftest','frozen_mid','missing','rebound','stale','old_veto','overrange']:
        for q in [3.25,3.29,3.30,3.31,3.32,3.33,3.34,3.35,3.36,3.37,3.38,3.382593,3.40]:
            for dx,b in product((-.015,0.,.015),(-.05,0.,.05)):
                p=check(q,mode,dx,b)
                if mode=='nominal':
                    if q<=3.30:assert not p
                    if q>=3.38:assert p
                elif mode=='frozen_mid':assert p
                else:assert not p
                rows.append(dict(mode=mode,left=q,right=3.4,offset=dx,delta_fraction=b,permitted=p))
    with open(P/'permit_270101_1538.csv','x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(len(rows),'tested combinations')

"""Prove graph coloring obstructions by unit propagation."""
from weights_261231_1723 import members
import numpy as np
from collections import deque
import sys,time
from itertools import combinations
from pathlib import Path
import json
def database(file):
 s=np.load(file)
 G=np.unpackbits(s['A'],axis=1)[:,:len(s['ids'])].astype(bool)
 ids=s['ids']
 A=[int.from_bytes(row.tobytes(),'little')for row in np.packbits(G,axis=1,bitorder='little')]
 return ids,G,A

def propagate(A,buckets,queue,limit=1):
 n=len(A);allv=(1<<n)-1
 while queue:
  vertex,k=queue.pop()
  bit=1<<vertex
  if not buckets[k]&bit:return None
  buckets[k]&=~A[vertex]
  for j in range(len(buckets)):
   if j!=k:buckets[j]&=~bit
  if queue:continue
  seen=multi=0
  for b in buckets:
   multi|=seen&b
   seen|=b
  if seen!=allv:return None
  forced=seen^multi
  more=0
  for k,b in enumerate(buckets):
   f=b&forced
   delete=0
   for j in members(f):delete|=A[j]
   if f&delete:return None
   if b&delete:
    buckets[k]^=b&delete
    more+=1
  if more:
   j=next(members(forced))
   queue.append((j,next(i for i,b in enumerate(buckets)if(b>>j)&1)))
 if limit<=0:return buckets
 seen=multi=trip=0
 for b in buckets:
  trip |= multi&b
  multi |= seen&b
  seen |= b
 dual=multi^trip
 for j in members(dual):
  idx=[i for i,b in enumerate(buckets)if(b>>j)&1]
  for k in idx:
   if propagate(A,buckets.copy(),[(j,k)],0) is None:
    return propagate(A,buckets,[(j,idx[1-idx.index(k)])],limit)
 return buckets
def solve(file,starter):
 ids,G,A=database(file)
 core=np.flatnonzero(np.isin(ids,starter)).tolist()
 assert len(core)==len(starter) and G[np.ix_(core,core)].sum()==len(core)*(len(core)-1)
 m=len(ids);n=len(core);allv=(1<<m)-1
 print('init',len(core),flush=True)
 for level in [0,1]:
  slots=propagate(A,[allv]*n,list(zip(core,range(n))),level)
  print(level,'infeasible' if slots is None else [b.bit_count() for b in slots],flush=True)
  if slots is None:break
if __name__=='__main__':solve(sys.argv[1],list(map(int,sys.argv[2:])))

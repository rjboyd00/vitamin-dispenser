from color_261231_1726 import *
from certify_261231_1658 import SWAPS22
def shrink(file,starter):
 ids,G,A=database(file)
 core=np.flatnonzero(np.isin(ids,starter)).tolist()
 assert len(core)==len(starter)
 singles=[*core]
 n=len(core)
 def impossible(rows):
  graph=G[np.ix_(rows,rows)]
  neighbors=[int.from_bytes(row.tobytes(),'little')for row in np.packbits(graph,axis=1,bitorder='little')]
  return propagate(neighbors,[(1<<len(rows))-1]*n,list(zip(range(n),range(n))),0) is None
 rest=[i for i in range(len(ids)) if i not in core]
 assert impossible(core+rest)
 rng=np.random.default_rng(3)
 for z in range(8):
  rng.shuffle(rest)
  for parts in [2,4,8,16,32,64,128,256,512,1024,4096]:
   old=len(rest)
   step=max(1,len(rest)//parts)
   for i in range(len(rest)//step,-1,-1):
    trial=rest[:i*step]+rest[(i+1)*step:]
    if impossible(core+trial):rest=trial
   if step==1:break
  print(ids[core].tolist(),ids[rest].tolist(),flush=True)
  break
if __name__=='__main__':shrink(sys.argv[1],SWAPS22)

from color_261231_1726 import *
source=json.loads(Path('bounds_261231_1727/fixed_bound_23_261231_1727.json').read_text())
ids,G,A=database('fixedrich_261231_1725.npz')
v={int(x):i for i,x in enumerate(ids)}
core=[v[i]for i in source['initial_clique']+source['forced_order']]
def impossible(rows):
 graph=G[np.ix_(rows,rows)]
 adj=[int.from_bytes(row.tobytes(),'little')for row in np.packbits(graph,axis=1,bitorder='little')]
 for j in range(39,21,-1):
  code=propagate(adj,[(1<<len(rows))-1]*23,list(zip([*range(22),j],range(23))),1)
  if code is not None:return False
 return True
if __name__=='__main__':
 rest=[i for i in range(len(ids))if i not in core]
 rng=np.random.default_rng(3)
 rng.shuffle(rest)
 for parts in [2,4,8,16,32,64,128,256,512,1024,4096]:
  step=max(1,len(rest)//parts)
  for i in range(len(rest)//step,-1,-1):
   trial=rest[:i*step]+rest[(i+1)*step:]
   if impossible(core+trial):rest=trial
  print(parts,len(rest),flush=True)
  if step==1:break
 print(ids[rest].tolist())

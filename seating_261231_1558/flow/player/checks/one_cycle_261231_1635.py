from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import campaign_261231_1625 as cp
from player.poses_261231_1617 import movie
c,name,load,r=2074,'line-wing','pile',0
scene=cp.setup(c,name,load,r)
seed=cp.seed(c,load,r)
code,q,stats=scene.motion(seed,load)
out=cp.score(scene,code,q,stats)
with cp.read() as db:old=cp.single(db,c,cp.NAMES.index(name),load,r)
assert old.tobytes()==out.tobytes() and out['nexit']==4 and code==0
times=stats[7+scene.n:7+2*scene.n]
print(seed,cp.decode(out),times,scene.cases[0]['label'])
print('z',q[::20,-35:].reshape(-1,5,7)[:,:,2].round(1))
with (ROOT/'player/checks/cycle_261231_1635.json').open('x')as f:
 json.dump(dict(movie=movie(scene,q),result=dict(**cp.decode(out),seed=seed),times=times.tolist(),saved=True),f)

from replay_270101_1504 import *
sys.path.insert(0,str(ROOT.parent/'double_stop_270101_1503'))
from family_270101_1506 import compare,legacy,OUT_J,Mark
class Verify(Mark,Trace):pass
with gzip.open(OUT_J/'family_270101_1506.csv.gz','rt')as f:rows=[r for r in csv.DictReader(f)if int(r['lower'])>1]
assert len(rows)==4
data={}
for j,r in enumerate(rows,438):
    a,=compare((*key(r),float(r['us']),1),[legacy],438000000,impl=Verify)
    diff={k:(a[k],x)for k,x in r.items()if (''if a[k]is None else str(a[k]))!=x}
    assert not diff,diff
    r.update(event=j,frames=track.frames,archived=0,group='four')
    data.update({str(j)+k:v for k,v in track.raw.items()})
with open(ROOT/'extra_270101_1512.csv','x')as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with open(ROOT/'extra_270101_1512.npz','xb')as f:np.savez_compressed(f,**data)

"""Resolve stationary cover intersection by clipping each transfer bank with the cover half-space."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from itertools import combinations
from scipy.spatial import ConvexHull
from confirm_261231_0027 import *
import feed_261230_1530 as engine
from inspect_261231_0018 import records,group,score
@lru_cache(None)
def revised(n,dr):
    assert n==PRIMARY
    parts=shape(n,dr)
    cover=next(t for t in parts if t['id']==67)
    endpts=sorted(set((v[1],v[2]) for v in cover['vertices'] if v[2]<80))
    (y0,z0),(y1,z1)=endpts
    def excess(v):return v[2]-z0-(z1-z0)*(v[1]-y0)/(y1-y0)
    out=[];removed=0
    for s in parts:
        if s['id'] in (63,64):
            v=np.array(s['vertices'])
            keep=[a for a in v if excess(a)<=0]
            for i,j in ((0,1),(1,2),(2,0),(3,4),(4,5),(5,3),(0,3),(1,4),(2,5)):
                a,b=v[i],v[j]
                da,db=excess(a),excess(b)
                if da*db<0:keep.append(a+da/(da-db)*(b-a))
            assert max(map(excess,keep))<1e-6
            removed+=ConvexHull(v).volume-ConvexHull(keep).volume
            s=dict(s,vertices=np.array(keep).tolist())
        out.append(s)
    print(dr,'trimmed volume mm^3',removed,flush=True)
    assert abs(removed-{'H24':.310,'H22':8.191}[dr])<.002
    return out
def main():
    engine.shape=revised
    for dr in ('H22','H24'):walls(PRIMARY,dr)
    prior=group([r for r in records('confirm') if r['design']==PRIMARY and r['case']==OFF],'signature')
    output=[]
    with ThreadPoolExecutor(9) as pool:
        for rs in pool.map(run,tasks([(PRIMARY,OFF)],12.5)):
            old=prior.pop((rs[0]['signature'],))
            diff={k for t,q in zip(rs,old) for k,v in t.items() if str(v)!=q[k]}
            if len(old)!=len(rs):diff.add('termination')
            new=[{k:str(v) for k,v in t.items()} for t in rs]
            a,b=score(old),score(new)
            output.append(dict(pill=a['pill'],seed=a['seed'],turns=len(rs),fields_changed=' '.join(sorted(diff)),
                passed_before=a['passed'],passed_after=b['passed'],partial_before=a['partial'],partial_after=b['partial'],
                stop_after=b['stop'],press_after=b['press']))
    assert not prior
    with (ROOT/'check'/f'trim_{stamp()}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(output[0]));writer.writeheader();writer.writerows(output)
    print(len(output),'fills, changes on',sum(bool(t['fields_changed']) for t in output))
if __name__=='__main__':main()

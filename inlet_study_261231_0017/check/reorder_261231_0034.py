"""Sensitivity to a change in point order only. Nominal trajectory compared with two alternative encodings."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from trim_261231_0032 import *
from model_261230_1440 import solid
@lru_cache(None)
def flip(n,dr):
    parts=shape(n,dr)
    return [dict(s,vertices=s['vertices'][::-1]) if s['id'] in (63,64) else s for s in parts]
def main():
    for key,model in [('point_order',flip),('trimmed',revised)]:
        changed=0
        for dr in ('H22','H24'):
            for a,b in zip(shape(PRIMARY,dr),model(PRIMARY,dr)):
                if a['id'] not in (63,64):continue
                v,w=a['vertices'],b['vertices']
                if key=='point_order':assert np.array_equal(np.array(v),np.array(w)[::-1])
                changed+=int(solid(v)!=solid(w))
        print(key,changed,'of 4 bank serializations changed',flush=True)
        engine.shape=model;walls.cache_clear()
        if not changed:continue
        for dr in ('H22','H24'):walls(PRIMARY,dr)
        pr=group([t for t in records('confirm') if t['design']==PRIMARY and t['case']==OFF],'signature')
        output=[];switches=0;diff=0
        with ThreadPoolExecutor(14) as pool:
            for rs in pool.map(run,tasks([(PRIMARY,OFF)],12.5)):
                old=pr.pop((rs[0]['signature'],))
                new=[{k:str(v) for k,v in t.items()} for t in rs]
                diff+=int(new!=old)
                switches+=int(score(old)['passed']!=score(new)['passed'])
                output.extend(new)
        assert not pr
        with (ROOT/'check'/f'{key}_{stamp()}.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
        g=group(output,'signature')
        print(len(g),diff,'changed records',switches,'status flips',sum(score(r)['passed'] for r in g.values()),'clean',sum(score(r)['partial'] for r in g.values()),'partial',flush=True)
if __name__=='__main__':main()

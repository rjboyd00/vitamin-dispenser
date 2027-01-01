"""Check body-to-world round trips through every actual candidate family."""
from test_poses_261231_1623 import verify,HERE
import plan_261231_1622 as plan
import json
count=0
errors=[]
for i,name in enumerate(plan.NAMES):
    c=12519
    load='pile' if name=='line-wing' else plan.LOADS[i%4]
    rep=0
    scene=plan.setup(c,name,load,rep)
    code,samples,stats=scene.motion(plan.seed(c,load,rep),load)
    assert samples is not None and len(samples)>0,name
    if code:print('Partial recording',name,code,len(samples))
    output,worst=verify(scene,samples)
    score=plan.decode(plan.score(scene,code,samples,stats))
    score['seed']=plan.seed(c,load,rep)
    errors.append(worst)
    if name in ('line-wing','line-stairs-reverse','drum-matched','hopper-brush'):
        path=HERE/(name+'_261231_1625.json')
        path.write_text(json.dumps(dict(movie=output,result=score,saved=False),allow_nan=False))
    count+=1
print('Verified',count,'of',len(plan.NAMES),'sampled cases, max error',max(errors))

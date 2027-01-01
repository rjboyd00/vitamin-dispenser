"""Extended flat landing fork stroke and finite ray checks in mm. Inert reference only."""
from pathlib import Path
import sys, csv,json
D=Path(__file__).resolve().parent
P=D.parent/'port_fit_270101_1314'
sys.path[:0]=[str(P),str(D.parent/'inlet_fit_270101_1306')]
from ports_270101_1317 import reopen,tube,RAYS
from inlet_270101_1309 import box,sign_span,gate_solid,jaw,ray,nominal_fit,cylinder,cq,np
stamp='270101_1437'
parts=reopen(P/'platform_1mm_270101_1317.step')
tags=('left_fork','right_fork')
fixed={k:s for k,(s,c)in parts.items()if k not in tags}
with (P/'trial_270101_1317.csv').open()as f: samples=list(csv.DictReader(f))
assert len(samples)==864
dx,dz=np.array([(float(r['dx']),float(r['dz']))for r in samples]).T
values=[]
for gap in (3.30,2.20,1.40,.60):
    travel=5.05-gap/2
    sight=36-travel+.10
    sw=[box(sign_span(s,gap/2,36),[-12,12],[22.85,24])for s in (-1,1)]
    faces=[jaw(s,'flat',travel)for s in (-1,1)]
    for s,t,i in zip((-1,1),tags,range(2)):
        assert abs(faces[i].cut(sw[i]).Volume())<1.e-6
        assert abs(faces[i].cut(parts[t][0].translate(((3.4-travel)*s,0,0))).Volume())<1.e-6
    assert abs(sw[0].distance(sw[1])-gap)<1.e-6
    obstacles=dict(**fixed,drum=cylinder(22,-14.8,14.8),gate_travel=gate_solid(9.65,True))
    clear={k:min(o.distance(w)for w in sw)for k,o in obstacles.items()}
    assert min(clear.values())>.24999,clear
    high=min(ray(y).distance(w)for y in [-10.,-6.75,-4.45]for w in sw)
    low=min(tube(x,z,.15).distance(w)for x,z in RAYS for w in sw)
    beams=[cq.Solid.makeCylinder(.15,28,(s*sight,-14,23.40),(0,1,0))for s in (-1,1)]
    mount=min(w.distance(o)for w in beams for o in obstacles.values())
    ranges=np.min([np.hypot(np.maximum(gap/2-np.abs(x+dx),0),np.maximum(22.85-z-dz,0))-.15 for x,z in RAYS],axis=0)
    q=dict(gap=gap,stroke=travel,tail=36-travel,new_witness_axis=sight,
           old_witness_halfblocked_shortfall=travel-3.30,witness_to_fixed=mount,
           upper=high,lower=low,worst=min(ranges),clip=int(sum(ranges<=0)),risk005=int(sum(ranges<=.05)),
           adverse_seed=samples[int(np.argmin(ranges))]['seed'],fixed=clear)
    print(q,flush=True)
    values.append(q)
    if gap==1.40:
        ass=cq.Assembly(name='split14')
        for k,(v,c)in parts.items():
            ass.add(faces[tags.index(k)]if k in tags else v,name=k,color=c)
        output=D/f'closed14_{stamp}.step'
        assert not output.exists()
        ass.export(str(output))
        reload={k:v for k,(v,c)in reopen(output).items()}
        assert reload.keys()==parts.keys()and all(v.isValid()for v in reload.values())
        q['fit']=nominal_fit(reload)
        assert abs(reload['left_fork'].distance(reload['right_fork'])-gap)<1.e-6
with (D/f'limits_{stamp}.json').open('x')as f:json.dump(values,f,indent=2)

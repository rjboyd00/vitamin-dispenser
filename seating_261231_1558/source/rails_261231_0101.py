"""Earlier transfer fixed in every arm. Coordinates in mm, feed toward positive Y."""
import sys
sys.modules.setdefault("rails_261231_0101",sys.modules[__name__])
from feed_261230_1530 import *
from channel_261230_1533 import cases
from transition_261231_0018 import Entry,variant
ENTRY=Entry(boost=1.5,drop=3.2,hood=5.5)
REF=variant('twelve_neat','vslow15',ENTRY,hz=12,ry=2.4,rz=2.4)
OFF='low23_quiet'
PREV=json.loads((ROOT/'input/validation_261231_0017.json').read_text())['packs']
LARGE=[p for p in TEST if p['drum']=='H24']
OLDER=[p for p in PREV if p['drum']=='H24']
assert len(LARGE)==36 and len(OLDER)==24
def rail(name,**kw):
    return variant('r_'+name,REF,ENTRY,**kw)
OPEN=set()
def reshape(name,drum,parts):
    from profile_261231_0103 import CAPS,form
    if name in OPEN:
        # Remove the 2.1 mm intrusion on each side, retaining the original bottle.
        parts=[dict(o) for o in parts]
        for o in parts:
            if o['id'] in (48,49):
                back=o['id']==48
                v=np.array(o['vertices'])
                v[np.isclose(v[:,1],-69.9 if back else -46.1),1]=-72 if back else -44
                o.update(vertices=v.tolist(),center=v.mean(axis=0).tolist(),half_size=(np.ptp(v,axis=0)/2).tolist())
    return form(name,drum,parts) if name in CAPS else parts
DRIVE=[REF,rail('locked',ry=0,rz=0,hz=0)]
for hz in [8,10,12,14,16]:
    for dy,dz in [(2.4,2.4),(2.7,1.4),(1.4,2.7),(1.6,1.6)]:
        if hz==12 and dy==dz==2.4:continue
        DRIVE.append(rail(f'orbit_{hz}_{int(dy*10)}_{int(dz*10)}',hz=hz,ry=dy,rz=dz))
for phase in [1,45,90,135,225,270]:
    DRIVE.append(rail(f'phase_{0 if phase==1 else phase}',phase=phase))
for name,kw in [('lift',dict(ry=0)),('push',dict(rz=0)),('reverse',dict(ry=-2.4)),('sync10',dict(phase=1,hz=10)),('sync14',dict(phase=1,hz=14)),('syncoval',dict(phase=1,ry=2.7,rz=1.4))]:
    DRIVE.append(rail(name,**kw))
STEP=[REF,rail('smooth',teeth=1,relief=0)]
for n in (3,4,5,6,8,10):
    for h in (1.2,2.7,4.2):
        if n==5 and h==2.7:continue
        STEP.append(rail(f'step_{n}_{int(h*10)}',teeth=n,relief=h))
for n in (3,5,7):
    for lag in (.25,.5):
        STEP.append(rail(f'lag_{n}_{int(lag*100)}',teeth=n,stagger=lag))
if __name__=='__main__':
    build()
    batch('motion',jobs(DRIVE,LARGE[:12],OFF,25,3),workers=13)
    batch('pitch',jobs(STEP,LARGE[:12],OFF,25,3),workers=13)

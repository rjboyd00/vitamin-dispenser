"""Exploratory 2 by 2 on the 8-tooth quarter-pitch runner. Reuse unchanged common control."""
from common_261231_1452 import *
from promote_261231_1448 import *
from pathlib import Path

def rig(profile,z):
    s=Saw(8,profile,2.7,.25)
    if z==45 and profile=='saw':return QUARTER
    if z==45:return register(s)
    name=f'raised{z}_'+s.tag
    base=register(s)
    add(name,replace(STAGES[base],bottom=z),base=base)
    cores[name]=cores[base];settings[name]=settings[base]
    SAWS[name]=s
    return name
COMBO=[rig(p,z) for z in (45,49) for p in ('saw','reverse')]
def checks():
    assert engine.walls(QUARTER,'H24')==engine.walls(Saw(8,'saw',2.7,.25).tag,'H24')
    for j in [0,1]:
        a,b=[shape(COMBO[k],'H24') for k in (j,j+2)]
        assert len(a)==len(b)
        for item,new in zip(a,b):
            delta=np.array(new['vertices'])-np.array(item['vertices'])
            assert np.allclose(delta,[0,0,4 if item['id'] in [130,131] else 0])
        for geom in [a,b]:
            assert [p['move'] for p in geom if p['id'] in (130,131)]==[3,4]
    assert len({engine.walls(n,'H24') for n in COMBO})==4
if __name__=='__main__':
    checks()
    execute('combined',COMBO[1:],MATCHED,workers=12)

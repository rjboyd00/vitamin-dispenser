from changes_261231_1602 import *
from section_261231_1503 import COMBO
from pathlib import Path
from collections import Counter
extra={'pitch3':saw(3,.25,beta=115),'pitch5':saw(5,.25,beta=115),'aligned':saw(8,0,beta=115),
       'half':saw(8,.5,beta=115),'reverse':COMBO[1]}
catalog={}
for name,arm in list(zip(ARMS,ARMS))+list(extra.items()):
    items=shape(arm,'H24')
    keep=[o for o in items if 54<=o['id']<130 or o['id'] in [132,133]]
    catalog[name]=[dict(id=o['id'],role=o['role'],move=o['move'],rotor=o['rotor'],vertices=o['vertices'])for o in keep]
    assert len([o for o in keep if o['rotor']])==9
with Path('hardware_261231_1614.json').open('x')as f:json.dump(catalog,f,separators=(',',':'))

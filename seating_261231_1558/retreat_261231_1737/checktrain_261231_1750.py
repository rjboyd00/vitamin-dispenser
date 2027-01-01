"""Fresh paired starts for two preselected shoe locations, three bodies and manufacturing variation."""
from crossfeed_261231_1748 import *
from tandem_261231_1740 import Tandem
from copy import deepcopy
import profile_261231_1748 as fixtures
from pathlib import Path
class Train(Profile):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        doc=ET.fromstring(self.xml)
        world=doc.find('worldbody')
        extra=deepcopy(world.find("body[@name='pill1']"))
        extra.set('name','pill2')
        extra.set('pos','0 0 100')
        world.append(extra)
        # Extend only the upstream support and side walls by 16 mm.
        for geom in world.findall("geom"):
            pos,size=[np.fromstring(geom.get(k),sep=' ') for k in ('pos','size')]
            if pos[1]-size[1]<-self.L:
                pos[1]-=8
                size[1]+=8
                geom.set('pos',vec(pos))
                geom.set('size',vec(size))
        self.xml=ET.tostring(doc,encoding='unicode')
        self.model=mj.MjModel.from_xml_string(self.xml)
        self.data=mj.MjData(self.model)
    pose=Tandem.pose
    run=Tandem.run

def train_panel():
    avoid={lib.cases[i]['id'] for i in challenge_cases()+DEV+TEST+panel()}
    rows={}
    for i,r in enumerate(lib.cases):
        if r['id'] not in avoid:rows.setdefault(r['id'],i)
    return random.Random(889115).sample(list(rows.values()),128)

if __name__ in ('__main__','__mp_main__'):
    fixtures.Profile=Train

if __name__=='__main__':
    fixtures.execute('train',train_panel(),6,['0_0_base','0_1_base'],1905000000,
            [(.00025,.83,.23),(.00025,.50,.30),(.000125,.50,.30)],workers=4)

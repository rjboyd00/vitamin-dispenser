"""Move the stationary +X lip laterally. Pocket and incoming ramp remain unchanged."""
import xml.etree.ElementTree as ET
from functools import lru_cache
import numpy as np
@lru_cache(None)
def edge(cls,offset=.40):
    if not offset:return cls
    assert 0<offset<=.8
    class Relief(cls):
        def track(self):
            super().track()
            assert 'mesh="m48"' in self.static[75]
            m,=[j for j,a in enumerate(self.assets) if 'name="m48"' in a]
            shape=ET.fromstring(self.assets[m])
            v=np.fromstring(shape.attrib['vertex'],sep=' ').reshape(-1,3)
            assert abs(v[:,0].min()-4.875)<1e-5 and abs(v[:,0].max()-31)<1e-5
            v[v[:,0]<5,0]+=offset
            shape.set('vertex',' '.join(map(str,v.ravel())))
            self.assets[m]=ET.tostring(shape,encoding='unicode')
            for j in (51,54):
                g=ET.fromstring(self.static[j])
                p=np.fromstring(g.attrib['pos'],sep=' ')
                h=np.fromstring(g.attrib['size'],sep=' ')
                assert abs(p[0]-h[0]-4.875)<1e-6
                p[0]+=offset/2;h[0]-=offset/2
                g.set('pos',' '.join(map(str,p)));g.set('size',' '.join(map(str,h)))
                self.static[j]=ET.tostring(g,encoding='unicode')
    Relief.__name__=cls.__name__+'Edge'+str(round(offset*100))
    return Relief

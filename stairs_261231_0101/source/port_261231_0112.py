"""Exploratory matched outlet test. Vertices are the authoritative collision geometry."""
from verification_261231_0109 import *
import rails_261231_0101 as rails
FLUSH=flush(SYNC)
WIDE=variant('r_sync14_30',SYNC,ENTRY)
def widen(part):
    i=part['id']
    if i not in (48,49,51,52) and not (i<48 and i%3!=2):return part
    v=np.array(part['vertices'])
    if i in (48,49):v[np.isclose(v[:,1],-69.9 if i==48 else -46.1),1]=-73 if i==48 else -43
    elif i in (51,52):
        mask=np.isclose(abs(v[:,0]),14.)
        v[mask,0]*=15/14
    else:
        a=(i//3)*np.pi/8
        out=np.array([np.cos(a),np.sin(a)])
        side=np.array([-out[1],out[0]])
        mask=v[:,2]<111
        # Keep wall thickness and the original 40 mm bottle body. Move the narrow end of the shoulder.
        if i%3==0:
            width=(v[:,:2]-[0,-58])@side
            v[:,:2]+=np.outer(width/14,side)
        v[mask,:2]+=out
        assert abs(min((v[:,:2]-[0,-58])@out)-15)<2e-5
    return dict(part,vertices=v.tolist(),center=v.mean(0).tolist())
def adjust(name,drum,parts):
    if name==WIDE:return [widen(o) for o in parts]
    return normal(name,drum,parts)
normal=rails.reshape
rails.reshape=adjust
if __name__=='__main__':
    for o in shape(WIDE,'H24'):
        if o['id'] in [0,1,48,49,51,52]:print(o['role'],np.min(o['vertices'],0),np.max(o['vertices'],0))
    batch('outlet',jobs([FLUSH,WIDE],NEW,OFF,12.5,5),workers=7)

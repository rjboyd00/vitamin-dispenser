"""Continuous 40-to-30 mm contraction over 28 mm instead of the short bottle shoulder."""
from clutch_261231_1231 import *
TAPER={}
def neck(arm):
    name=arm+'_cone'
    assert name not in TAPER
    variant(name,arm,ENTRY)
    STAGES[name]=STAGES[arm]
    TAPER[name]=arm
    return name
before_cone=rails.reshape
def cone(name,drum,parts):
    shape=before_cone(name,drum,parts)
    if name not in TAPER:return shape
    out=[]
    for part in shape:
        i=part['id']
        if i<48 and i%3==1:continue
        if i<48 and i%3==0:
            a=(i//3)*np.pi/8
            u=np.array([np.cos(a),np.sin(a)])
            t=np.array([-np.sin(a),np.cos(a)])
            v=[]
            for z,r in [(88.,15.),(116.,20.)]:
                for d in (0,2):
                    for side in [-1,1]:
                        xy=[0,-58]+u*(r+d)+t*side*(r+.50)*np.tan(np.pi/16)
                        v.append([*xy,z])
            part=piece(i,'neck',v)
        if i in (48,49,51,52):
            v=np.array(part['vertices'])
            if i in (48,49):
                v[np.isclose(v[:,1],-73 if i==48 else -43),1]=-74 if i==48 else -42
            else:
                v[np.isclose(abs(v[:,0]),15.),0]*=16/15
            part=piece(i,part['role'],v.tolist())
        out.append(part)
    return out
rails.reshape=cone
CONE=neck(BARE)
TRIAL=[BARE,CONE]
for arm in ['vee15_fixed','vee12_r18','front13_g35_h16_z45_s67_t30','vee13.5_low2_r45_z45','front13_low2_r45_z45','vee12_low2_r80_z45']:
    TRIAL.extend([arm,neck(arm)])
if __name__=='__main__':
    checklist(TRIAL)
    batch('taper',jobs(TRIAL,NEW[36:48],OFF,25,7),workers=12)

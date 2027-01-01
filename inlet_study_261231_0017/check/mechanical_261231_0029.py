"""Swept bounds on all moving fingers and a rotor separation check for new stationary throat surfaces."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from parts_261231_0028 import *
from mount_261231_0021 import PITCH
from clearance_261230_1535 import survey
def main():
    names=sorted(set(ARMS+SCREENS['quick']+SCREENS['old']+GROUP+PITCH+[LOW,CAP,RAMP]))
    # The modified floor starts at z=23 or higher. Throat and flare relief only remove material.
    for k in names:
        for dr in ('H22','H24'):
            parts=shape(k,dr)
            assert max(np.hypot(np.array(t['vertices'])[:,0],np.array(t['vertices'])[:,2]).max() for t in parts if t['rotor'])<22.01
            for s in parts:
                a=np.array(s['vertices'])
                if s['id'] in (62,63,64,65,66,67):
                    assert a[:,2].min()>=23-1e-6
                if s['id'] in (69,70,95,96):
                    assert np.hypot(abs(a[:,0]).min(),a[:,2].min())>=22.49
    data,issues=survey(names)
    print('designs',len(names),'comparisons',sum(d['comparisons'] for d in data),'issues',len(issues))
    print('gap lower bound',min(d['min_positive_axis_gap_mm'] for d in data))
    for label,rows in [('clearance',data),('geometry_issues',issues)]:
        if not rows:continue
        with (ROOT/'check'/f'{label}_{stamp()}.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    assert not issues,issues[:2]
if __name__=='__main__':main()

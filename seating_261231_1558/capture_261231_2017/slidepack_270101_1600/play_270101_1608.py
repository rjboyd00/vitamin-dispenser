"""Adverse poses geometrically possible for the plain plate with no actuator constraining it."""
from fixture_270101_1604 import *
from scipy.optimize import brentq

def yaw_test(rig):
    arm=(rig.stop+rig.back)*.5
    end=arm-rig.front
    angle=brentq(lambda t:4.58/math.cos(t)+(rig.back-arm)*math.tan(t)-4.90,0,.08)
    corner_gap=.175+end*(1-math.cos(angle))-4.58*math.sin(angle)
    cap=box((-7,7),(-14.8,-12.375),(10,22))
    y=rig.floor().rotate((0,arm,0),(0,arm,1),math.degrees(angle))
    assert interference(y,rig.frame())<1e-6 and interference(y,rig.lid())<1e-6
    assert abs(y.distance(cap)-corner_gap)<1e-6
    return dict(angle_deg=math.degrees(angle),min_cap_gap_mm=corner_gap,nose_shift_mm=end*math.sin(angle))

def pitch_test(rig):
    # Pivot against the rear bearing edge, contacting the guide only on that edge.
    # A 0.02 mm sideways offset places the highest point inside the side wall footprint.
    beam=rig.back-rig.front
    angle=brentq(lambda t:beam*math.sin(t)+5.4*(math.cos(t)-1)-.35,0,.05)
    lid=rig.lid()
    def pose(deg):
        return rig.floor().translate((.02,0.,0.)).rotate((0,rig.back,12.95),(1,rig.back,12.95),-deg)
    limit=math.degrees(angle)
    assert pose(limit-.005).distance(lid)>.001
    assert pose(limit).distance(lid)<1e-5
    high=pose(limit+.1)
    overlap=interference(lid,high)
    assert overlap>1.e-7 and interference(rig.frame(),high)<1.e-7
    return dict(angle_deg=limit,at_limit_plus_0p1_overlap_mm3=overlap)

if __name__=='__main__':
    report=dict(yaw=yaw_test(Coupon()),pitch=pitch_test(Coupon()))
    print(report)
    with (ROOT/'play_270101_1608.json').open('x')as f:json.dump(report,f,indent=2)


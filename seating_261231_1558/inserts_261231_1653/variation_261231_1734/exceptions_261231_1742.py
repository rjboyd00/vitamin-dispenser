"""Verify two scaled-down copies in the minimum possible large-tolerance box."""
from fractions import Fraction as Q
from datetime import datetime
import json
import numpy as np
from geometry_261231_1735 import HERE, Library
from witnesses_261231_1737 import find

IDS = [131, 134, 4442, 6020, 6953]
PILL, MACHINE = Q(1,5), Q(1,10)
CLEARANCE, AIR = Q(1,2), Q(1,1000000)


def rotation(x, y, z, w):
    v = x*x + y*y + z*z + w*w
    assert v > 0
    nums = ((v-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
            (2*(x*y+z*w), v-2*(x*x+z*z), 2*(y*z-x*w)),
            (2*(x*z-y*w), 2*(y*z+x*w), v-2*(x*x+y*y)))
    return np.array([[Q(k,v) for k in row] for row in nums], object)


def verify(lib, i, q, n):
    R = rotation(*q)
    n = np.asarray(n, object)
    v = lib.vertices(i)[:, [2,0,1]]
    points = np.array([[Q(float(z)) for z in row] for row in v], object)
    spans = np.ptp(points,axis=0)
    box = np.sort(spans)[::-1] + PILL + CLEARANCE + 2*MACHINE
    small = points * ((spans-PILL)/spans)

    def place(points, sign):
        free = (box - np.ptp(points,axis=0))/2
        assert min(free) > AIR
        moved = points - (points.max(0)+points.min(0))/2
        moved += sign * np.where(n>=0,1,-1) * (free-AIR)
        assert np.all(abs(moved) <= box/2-AIR)
        return moved

    a = place(small@R,-1)
    b = place((small*np.array([-1,-1,1], object))@R,1)
    gap = min(b@n) - max(a@n)
    assert gap > 0
    return list(map(float,box)), float(gap/sum(abs(n)))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Keep checks enabled')
    data = Library()
    results = []
    for i in IDS:
        body = data.body(i) * (1. - .20/data.raw[i])
        proof = find(body,data.d[i]+.90)
        q = np.rint(np.array(proof['quaternion_xyzw'])*1e10).astype(int).tolist()
        n = np.rint(np.array(proof['normal'])*1e9).astype(int).tolist()
        box, gap = verify(data.catalog,i,q,n)
        results.append(dict(row=i,box_mm=box,quaternion_xyzw=q,normal=n,gap_lower_mm=gap))
        print(i,box,gap)
    target = HERE/datetime.now().strftime('blocked_%y%m%d_%H%M.json')
    with target.open('x') as out:
        json.dump(results,out,indent=2)
    for item in json.loads(target.read_text()):
        verify(data.catalog,item['row'],item['quaternion_xyzw'],item['normal'])

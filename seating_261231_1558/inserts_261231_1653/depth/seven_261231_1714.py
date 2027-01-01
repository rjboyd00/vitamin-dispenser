"""Disjoint necessary depth intervals from concrete two-body packings. Exact rational arithmetic."""
from fractions import Fraction as Q
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "library"))
from catalog_261231_1610 import Catalog

# row, actual depth (micrometres), integer quaternion xyzw, separating direction
I = (0, 0, 0, 1)
SIDE = (1, 0, 0, 1)
TURN = (7049270, 554790, -554790, 7049270)
CASES = [
    (131, 2190, I, (0, -2222, 99975)),
    (6020, 2520, SIDE, (0, 1, 0)),
    (5254, 3310, SIDE, (1818, 99983, 288)),
    (7414, 4496, (7071200, 228931, -397313, 7056052), (-4806, -99883, -565)),
    (8278, 6880, TURN, (0, 1, 0)),
    (4968, 11700, TURN, (0, 1, 0)),
    (4006, 22160, I, (0, 0, 1)),
]


def rotation(x, y, z, w):
    v = x*x + y*y + z*z + w*w
    rows = ((v-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
            (2*(x*y+z*w), v-2*(x*x+z*z), 2*(y*z-x*w)),
            (2*(x*z-y*w), 2*(y*z+x*w), v-2*(x*x+y*y)))
    return [[Q(k, v) for k in row] for row in rows]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def span(values):
    return max(values) - min(values)


def prove(catalog, row, depth_um, q, normal):
    vertices = [[Q(float(x)) for x in v] for v in catalog.vertices(row)[:, [2, 0, 1]]]
    length, width, h = sorted(map(span, zip(*vertices)), reverse=True)
    box = [length+Q(7,10), width+Q(7,10), Q(depth_um, 1000)]
    axes = rotation(*q)
    transformed = [[dot(a, v) for a in axes] for v in vertices]
    room = [s-span(coords) for s, coords in zip(box, zip(*transformed))]
    # Both copies' bounding boxes keep 0.0001 mm away from every pocket wall.
    eps = Q(1, 10000)
    assert min(room) > 2*eps
    shift = [(r-2*eps)*(1 if n >= 0 else -1) for n, r in zip(normal, room)]
    projections = [dot(normal, v) for v in transformed]
    gap = dot(normal, shift) - span(projections)
    assert gap > 0, (row, gap)
    lower, upper = h+Q(6,10), box[2]-Q(1,10)
    print(row, f"[{float(lower):.9f}, {float(upper):.3f})", "normal gap at least",
          f"{float(gap / sum(map(abs,normal))):.7f} mm")
    return lower, upper


if __name__ == "__main__":
    lib = Catalog(extended=True)
    intervals = [prove(lib, *c) for c in CASES]
    assert all(lower < upper for lower, upper in intervals)
    assert all(a[1] < b[0] for a,b in zip(intervals, intervals[1:]))
    print("Seven strictly disjoint necessary intervals verified.")

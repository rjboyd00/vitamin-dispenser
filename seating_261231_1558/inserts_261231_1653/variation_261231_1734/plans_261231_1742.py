"""Selected compact and extended floor sets. Run after assess_261231_1738.py."""
from assess_261231_1738 import run
from options_261231_1739 import assign
from geometry_261231_1735 import sides


def selected(data):
    plans = (
        ('seven', .10, .10, [2.4,3.0,3.8,4.9,6.4,8.6,11.8]),
        ('seven', .20, .10, [2.6,3.2,4.,5.,6.5,8.7,11.9]),
        ('eight', .10, .05, [1.8,2.3,2.9,3.6,4.5,5.9,8.1,11.8]),
        ('ten', .10, .10, [1.82,2.22,2.72,2.90,3.40,3.82,4.40,5.80,7.80,11.80]),
        ('fifteen', .20, .10, [2.4,2.6,2.9,3.0,3.2,3.4,3.6,3.7,4.0,4.1,4.7,5.1,6.4,8.3,11.9]),
    )
    for name, p, m, stops in plans:
        box = assign(data, p, m, stops)
        if name == 'ten':
            # The small triangular mesh needs finer nominal positioning. The allowed
            # span error stays at 0.10 mm regardless of the scale graduations.
            box[134, :2] = sides(data, p, m, pitch=.02)[134]
        yield name, p, m, box


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions must remain enabled')
    run(selected,'plans')

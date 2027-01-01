"""Recheck floor settings, including all fallback rows, without repeating the search."""
import numpy as np
from assess_261231_1738 import run, sides, WALL, GUARD


def assign(data, p, m, depths):
    ladder = np.array(depths, float)
    ids = np.searchsorted(ladder, data.d[:, 2] + p + m + WALL + GUARD)
    assert ids.max() < len(ladder)
    return np.column_stack([sides(data,p,m),ladder[ids]])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Keep checks enabled')
    def schedules(data):
        for name,p,m,depths in (
            ('modified_seven', .1,.1,[2.4,3.0,3.8,4.9,6.4,8.6,11.8]),
            ('modified_seven', .2,.1,[2.6,3.2,4.,5.,6.5,8.7,11.9]),
            ('nine_stops', .1,.1,[1.9,2.3,2.7,3.2,4.,5.2,6.8,8.9,11.8]),
            ('nine_stops', .2,.1,[2.4,2.8,3.1,3.6,4.3,5.3,6.8,8.9,11.9]),
            ('calibrated_nine',.1,.05,[1.8,2.2,2.6,3.1,3.9,5.1,6.7,8.9,11.8]),
        ):
            yield name,p,m,assign(data,p,m,depths)
    run(schedules,'options')

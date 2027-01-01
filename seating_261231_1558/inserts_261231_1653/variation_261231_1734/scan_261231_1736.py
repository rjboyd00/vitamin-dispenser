"""Find high-coverage floor schedules on a 0.1 mm grid by interval coverage."""
from pathlib import Path
from datetime import datetime
import sys
import numpy as np
from geometry_261231_1735 import Library, Checker, GUARD, WALL, load_solver, sides


def schedule(first, last, count=7):
    longest = int(first.max())
    candidates = np.arange(longest+1)
    score = np.zeros((count+1, longest+1), int)
    previous = np.zeros_like(score)
    gain = np.zeros((longest+1, longest+1), int)
    for hi in candidates[1:]:
        begins = first[(first <= hi) & (last >= hi)]
        gain[hi] = len(begins) - np.bincount(begins, minlength=longest+1).cumsum()
    for k in range(1, count+1):
        for hi in candidates[k:]:
            value = score[k-1, :hi] + gain[hi, :hi]
            pick = int(value.argmax())
            score[k, hi] = value[pick]
            previous[k, hi] = pick
    out = []
    for k in range(1, count+1):
        hi = int(score[k].argmax())
        selected = []
        for j in range(k, 0, -1):
            if not hi:
                break
            selected.append(hi)
            hi = previous[j, hi]
        selected.sort()
        covered = np.any([(first <= h) & (last >= h) for h in selected], axis=0)
        assert covered.sum() == score[k].max()
        out.append((selected, int(covered.sum())))
    return out


def scan(checker, machine):
    var = checker.variation
    side = sides(checker.data, var, machine)
    first = np.ceil((checker.data.d[:, 2] + GUARD + machine + WALL + var)*10).astype(int)
    # Smallest verified depth, then monotone bisection. An unverified test cuts off
    # the search conservatively. No failed test alone is treated as a double.
    last = first-1
    top = np.minimum(first.max()+1, np.ceil((2*checker.small[:, 2] - machine)*10)).astype(int)
    top = np.maximum(top, first+1)
    for j in range(10):
        ids = np.flatnonzero(top-last>1)
        if not len(ids):
            break
        test = first[ids] if j == 0 else (last[ids]+top[ids])//2
        hi = np.column_stack([side[ids], test/10])+machine
        ok = checker.examine(ids, hi) > 0
        last[ids[ok]] = test[ok]
        top[ids[~ok]] = test[~ok]
        print(var, machine, j, len(ids), 'passed', ok.sum(), flush=True)
    return first, last


if __name__ == '__main__':
    data = Library()
    solver = load_solver()
    variation, machine = map(float, sys.argv[1:])
    first, last = scan(Checker(data, solver, variation), machine)
    tag = datetime.now().strftime('%y%m%d_%H%M')
    key = f'intervals_p{round(variation*100):02d}_m{round(machine*100):02d}'
    path = Path(__file__).parent / f'{key}_{tag}.npz'
    with path.open('xb') as file:
        np.savez_compressed(file, first=first, last=last)
    print('Any certified depth', int((first<=last).sum()), 'miss', np.flatnonzero(last<first))
    for j, (settings, n) in enumerate(schedule(first,last,14),1):
        print(j, settings, n)

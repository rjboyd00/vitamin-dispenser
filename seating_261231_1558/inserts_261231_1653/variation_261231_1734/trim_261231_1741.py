"""Greedily recover the hard-to-cover rows, starting at the deepest necessary floor."""
import numpy as np
from geometry_261231_1735 import Library,Checker,load_solver,sides,WALL,GUARD
from options_261231_1739 import assign


def trim(data,solver,p,m):
    tests = Checker(data,solver,p)
    side = sides(data,p,m)
    required = np.ceil((data.d[:,2]+p+m+WALL+GUARD)*10)/10
    queue = np.argsort(-required)
    scheduled = []
    blocked = []
    while len(queue):
        depth = required[queue[0]]
        group = queue[required[queue]==depth]
        ok = tests.examine(group,np.c_[side[group],required[group]]+m)>0
        blocked.extend(group[~ok].tolist())
        queue = queue[len(group):]
        if not ok.any():
            continue
        scheduled.append(depth)
        while len(queue):
            batch = queue[:192]
            ok = tests.examine(batch,np.c_[side[batch],np.full(len(batch),depth)]+m)>0
            if ok.all():
                queue=queue[len(batch):]
            else:
                queue=queue[np.flatnonzero(~ok)[0]:]
                break
    floors=sorted(scheduled)
    new=assign(data,p,m,floors)
    valid = tests.examine(np.arange(len(new)),new+m)>0
    assert np.all(valid | np.isin(np.arange(len(new)),blocked))
    print(p, m, floors, int(valid.sum()),np.flatnonzero(~valid),flush=True)


if __name__=='__main__':
    data=Library()
    solver=load_solver()
    for p,m in [(.10,.10),(.20,.10),(.10,.05)]:
        trim(data,solver,p,m)

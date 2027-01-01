"""Repeat only starts aborted in one or both archived runs, retaining the original arm."""
from solver_270101_1229 import *
if __name__=='__main__':
    jobs={}
    for r in archives():
        if r['arm'] in ('stock','shelf') and r['outcome']=='numerical':
            jobs.setdefault((r['arm'],r['pose']),(r,Study,31.25))
    assert len(jobs)==43
    output(list(jobs.values()),'finer_270101_1232.csv')

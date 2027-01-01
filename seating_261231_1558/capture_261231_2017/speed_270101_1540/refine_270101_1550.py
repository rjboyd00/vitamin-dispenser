"""Repeating one start per load and model checks numerical sensitivity without enlarging n."""
import floor_270101_1547 as door
def check(job):
    rows=door.w.evaluate(job,door.tests[:2])
    a,b=[r for r in rows if int(r['cmd'])==1]
    for k in ('pose','sensor_config','trigger_s','unit'):
        assert a[k]==b[k],k
    return rows
if __name__=='__main__':
    door.w.batch.ROOT=door.OUT
    jobs=door.w.grid(31.25,[611],door.w.allids)
    assert len(jobs)==82
    door.w.sweep('floorcheck_270101_1550.csv.gz',check,jobs,5)


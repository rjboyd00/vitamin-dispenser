"""Replay the selected ten-depth table and the five impossibility witnesses."""
import csv
import gzip
import json
import numpy as np
from geometry_261231_1735 import HERE, Library, Checker, load_solver, assess
from exceptions_261231_1742 import verify, IDS


def main():
    if not __debug__:
        raise SystemExit("Run without -O to keep the geometric checks enabled")
    lib = Library()
    lib.audit()
    source = HERE / "ten_261231_1742.csv.gz"
    with gzip.open(source, 'rt', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(lib.d)
    assert all(int(row['row_id']) == i for i,row in enumerate(rows))
    box = np.array([[float(row[key]) for key in ('L','W','H')] for row in rows])
    assert len(np.unique(box[:, 2])) == 10
    margin, code = assess(lib, Checker(lib, load_solver(), .10), box, .10)
    assert margin.min() >= .50 and np.all(code > 0)
    print(len(rows), 'accepted meshes, minimum clearance', margin.min(), 'mm')
    cases = json.loads((HERE / 'blocked_261231_1742.json').read_text())
    assert [e['row'] for e in cases] == IDS
    for record in cases:
        _, gap = verify(lib.catalog,record['row'],record['quaternion_xyzw'],record['normal'])
        assert gap > 0
    print(len(cases), 'verified two-copy placements under +/- 0.20 mm pill variation')


if __name__ == '__main__':
    main()

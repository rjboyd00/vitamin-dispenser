"""Audit the original table and alternatives for deterministic tolerance scenarios."""
from datetime import datetime, timezone
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys
import numpy as np

from geometry_261231_1735 import HERE, BASE, Checker, Library, WALL, GUARD, assess, sides, load_solver
from witnesses_261231_1737 import place, find

FIELDS = ('plan', 'pill_mm', 'machine_mm', 'row_id', 'axis_order', 'length_mm', 'width_mm',
          'depth_mm', 'smallest_clearance_mm', 'meets_clearance', 'capacity_test', 'qualified')
LABEL = {1:'ellipsoid', 2:'polytope', 0:'unresolved', -1:'two_boxes', -2:'two_boxes', -3:'two_boxes'}
EXAMPLES = (131, 134, 473, 2074, 3661, 4442, 6020, 6953, 12519)


def rounded(data, p, m):
    return np.ceil((data.d + p + m + WALL + GUARD)*10)/10


def evaluate(data, checker, name, nominal, machine, out, examples):
    p = checker.variation
    high = nominal + machine
    margin, code = assess(data, checker, nominal, machine)
    worst = margin.min(1)
    enough = worst >= WALL
    passed = enough & (code > 0)
    label = np.array([LABEL[int(x)] for x in code], dtype='<U16')
    for i in np.flatnonzero(code <= 0):
        small = data.body(i)*(1.-p/data.raw[i])
        proof = find(small, high[i])
        if proof is not None:
            if code[i] == 0:
                label[i] = 'two_meshes'
            proof.update(plan=name, row_id=int(i), pill_mm=p, machine_mm=machine,
                         box=high[i].tolist(), minimum_spans=(data.raw[i]-p).tolist())
            examples.append(proof)
        elif code[i] < 0:
            # Direct bounding-box stacking still proves a pair even at sub-20 micron gaps.
            assert (np.sort(checker.small[i]*np.where(np.arange(3)==-code[i]-1, 2, 1))
                    < np.sort(high[i])).all()
    double = (label == 'two_meshes') | (label == 'two_boxes')
    stats = {
        'plan':name, 'pill_mm':p, 'machine_mm':machine, 'rows':len(code),
        'nominal_depths':len(np.unique(nominal[:,2])),
        'clearance_miss':int((~enough).sum()), 'minimum_clearance_mm':float(worst.min()),
        'ellipsoid':int((code == 1).sum()), 'polytope':int((code == 2).sum()),
        'box_pair':int((label=='two_boxes').sum()), 'additional_mesh_pair':int((label=='two_meshes').sum()),
        'all_pairs':int(double.sum()), 'unresolved':int((label=='unresolved').sum()),
        'clearance_miss_and_pair':int(np.sum((~enough) & double)),
        'qualified':int(passed.sum()), 'maximum_box_mm':high.max(0).tolist(),
        'example_rows':{str(i):[nominal[i].tolist(),float(worst[i]),str(label[i])]for i in EXAMPLES},
    }
    assert sum(stats[k] for k in ['ellipsoid','polytope','all_pairs','unresolved']) == len(code)
    print(name,p,machine,{k:stats[k] for k in ('clearance_miss','all_pairs','unresolved','qualified')},
          'unresolved IDs',np.flatnonzero(label=='unresolved')[:15],flush=True)
    for i, row in enumerate(nominal):
        out.writerow([name,p,machine,i,data.axes[i],*[f'{x:.3f}' for x in row],f'{worst[i]:.9f}',
                      int(enough[i]),label[i],int(passed[i])])
    return stats


def scenarios(data, selection):
    if selection == 'original':
        for u in (0.,.10,.20):
            yield 'original',u,.10,data.original
            if u:
                yield 'full_grid',u,.10,rounded(data,u,.10)
        calibrated = np.column_stack([sides(data,.05,.04), data.original[:,2]])
        yield 'calibrated_seven',.05,.04,calibrated
        yield 'calibrated_grid',.10,.05,rounded(data,.10,.05)
    else:
        raise ValueError(selection)


def run(scenarios, stem):
    data = Library()
    solver = load_solver()
    max_core = data.audit()
    tag = datetime.now().strftime('%y%m%d_%H%M')
    table = HERE / f'{stem}_rows_{tag}.csv.gz'
    witness = HERE / f'{stem}_pairs_{tag}.json.gz'
    summary = HERE / f'{stem}_summary_{tag}.json'
    checks, pairs = [], []
    with gzip.open(table, 'xt', newline='') as file:
        out = csv.writer(file)
        out.writerow(FIELDS)
        for name,p,m,box in scenarios(data):
            checks.append(evaluate(data,Checker(data,solver,p),name,box,m,out,pairs))
    with gzip.open(witness,'xt') as stream:
        json.dump(pairs, stream, separators=(',',':'))
    with gzip.open(witness,'rt') as stream:
        for record in json.load(stream):
            i=record['row_id']
            v=data.body(i)*(1-record['pill_mm']/data.raw[i])
            gap=place(v,np.array(record['box']),record['quaternion_xyzw'],np.array(record['normal']))
            assert abs(gap-record['gap_mm']) < 1e-8
    with gzip.open(table,'rt',newline='') as stream:
        assert sum(1 for row in csv.DictReader(stream)) == len(checks)*len(data.d)
    with summary.open('x') as stream:
        json.dump({'source':BASE.name,'table':table.name,'pairs':witness.name,'core_max_support':max_core,
                   'tests':checks},stream,indent=2)
    print('Verified',summary.name,len(pairs),'paired placements',flush=True)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions must remain enabled')
    run(lambda data:scenarios(data,'original'),'stress')

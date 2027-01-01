"""Create a self-contained pocket browser using projected outlines of the archived meshes."""
import csv, gzip, json, sys
from datetime import datetime
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial import ConvexHull
from base64 import b64encode
from inspect_261231_1654 import lib

ROOT=Path(__file__).resolve().parent
families=['d7','d6','d5','stop','fixed']
def pack():
    with gzip.open(ROOT/'pocket_assignments_261231_1718.csv.gz','rt') as file:
        settings=list(csv.DictReader(file))
    labels=defaultdict(list)
    for r in lib.cases:
        value=r['label']
        if not value.startswith('Korea ') and value not in labels[r['id']]:
            labels[r['id']].append(value)
    synonyms={12504:'dapagliflozin',12505:'ezetimibe',12506:'sertraline',12510:'ezetimibe'}
    result=[]
    outline_ids={};images=[]
    for i,r in enumerate(settings):
        assert int(r['row_id'])==i
        order=['LWT'.index(x) for x in r['pill_axes_in_box_order']]
        p=lib.vertices(i).astype(float)[:,[2,0,1]][:,order]
        spans=np.ptp(p,axis=0)
        scaled=np.rint((p-p.min(axis=0))*255/spans).astype('u1')
        projections=[]
        for axis in [1,2]:
            a=scaled[:,[0,axis]]
            hull=a[ConvexHull(a).vertices]
            proj=b64encode(hull.tobytes()).decode()
            if proj not in outline_ids:
                outline_ids[proj]=len(images);images.append(proj)
            projections.append(outline_ids[proj])
        plans=[]
        for family in families:
            b=[float(r[f'{family}_{a}_mm']) for a in ('length','width','depth')]
            assert np.min(b-spans)>=.5
            plans.append([*b,r[family+'_key'],int(r[family+'_test']=='surface')])
        title=' / '.join(labels[i]) or (r['shape'].capitalize()+' · row '+str(i))
        result.append([title,r['shape'],int(r['mesh_id']),r['case_ids'],r['pill_axes_in_box_order'],
                       list(spans.round(4)),projections,plans,synonyms.get(i,'')])
    assert len(result)==12684
    return json.dumps([result,images],ensure_ascii=False,separators=(',',':')).replace('</','<\\/')

def create():
    dest=ROOT/datetime.now().strftime('pocket_view_%y%m%d_%H%M.html')
    template=(ROOT/'layout_261231_1719.html').read_text()
    assert template.count('@@DATA@@')==1
    with dest.open('x') as f:f.write(template.replace('@@DATA@@',pack()))
    print(dest.name,dest.stat().st_size)
if __name__=='__main__':create()

"""Read canonical shapes. Coordinates in mm, columns X=width, Y=thickness, Z=length."""
from pathlib import Path
from collections import defaultdict
from functools import cached_property
import argparse
import csv
import json
import numpy as np

HERE=Path(__file__).resolve().parent
STAMP='261231_1610'
EXT='261231_1616'
INTS='id mesh_id n_vertices first_vertex n_faces first_face aliases'.split()
NUMS='width_mm thickness_mm length_mm mass_g volume_mm3'.split()
BOOLS='dynamic named selected mass_proxy geometry_proxy tilt current stress mass_conflict'.split()

class Catalog:
    def __init__(self, directory=HERE, extended=False):
        self.base=Path(directory)
        self.extended=extended
        with (self.base/f'geometry_{STAMP}.csv').open(encoding='utf-8',newline='') as f:
            self.rows=list(csv.DictReader(f))
        self.n_base=len(self.rows)
        if self.extended:
            with (self.base/f'escapement_{EXT}.csv').open(encoding='utf-8',newline='') as f:
                self.rows.extend(csv.DictReader(f))
        for i,r in enumerate(self.rows):
            for k in INTS:r[k]=int(r[k])
            for k in NUMS:r[k]=float(r[k])
            for k in BOOLS:r[k]=bool(int(r[k]))
            assert r['id']==i
        self.selected=[r for r in self.rows if r['selected']]
        with np.load(self.base/f'bodies_{STAMP}.npz',allow_pickle=False) as data:
            self._v=data['vertices']
            self.offsets=data['offsets']
        if self.extended:
            with np.load(self.base/f'escapement_{EXT}.npz',allow_pickle=False) as data:
                self._v=np.vstack((self._v,data['vertices']))
                self.offsets=np.r_[self.offsets,self.offsets[-1]+data['offsets'][1:]]
        assert len(self.offsets)==len(self.rows)+1 and self.offsets[-1]==len(self._v)
        self._v.flags.writeable=False
        self._faces=None

    def vertices(self,idx):
        if not 0<=idx<len(self.rows):raise IndexError(idx)
        a,b=self.offsets[idx:idx+2]
        return self._v[a:b]

    def faces(self,idx):
        if not 0<=idx<len(self.rows):raise IndexError(idx)
        if self._faces is None:
            with np.load(self.base/f'bodies_{STAMP}.npz',allow_pickle=False) as data:
                self._faces=data['faces']
            if self.extended:
                with np.load(self.base/f'escapement_{EXT}.npz',allow_pickle=False) as data:
                    self._faces=np.vstack((self._faces,data['faces']))
        row=self.rows[idx]
        return self._faces[row['first_face']:row['first_face']+row['n_faces']]

    @cached_property
    def _names(self):
        records=defaultdict(list)
        lookup={(r['id'],round(r['mass_g'],8)):r['case_id'] for r in self.cases}
        paths=[f'crosswalk_{STAMP}.csv']
        if self.extended:paths.append(f'escapement_sources_{EXT}.csv')
        for path in paths:
            with (self.base/path).open(encoding='utf-8',newline='') as f:
                for row in csv.DictReader(f):
                    i=int(row['id'])
                    row['case_id']=str(lookup[i,round(float(row['mass_g']),8)])
                    records[i].append(row)
        return records

    def aliases(self,idx):
        """Source rows for all whole masses of one shape. Fields use CSV strings."""
        if not 0<=idx<len(self.rows):raise IndexError(idx)
        return self._names[idx]

    def case_aliases(self,case_id):
        """Source rows for only the specified whole mass and shape."""
        if not 0<=case_id<len(self.cases):raise IndexError(case_id)
        return [r for r in self.aliases(self.cases[case_id]['id']) if int(r['case_id'])==case_id]

    @cached_property
    def cases(self):
        """One entry per geometry and whole mass. Use case_id for runs and id for vertices."""
        groups=defaultdict(list)
        with (self.base/f'crosswalk_{STAMP}.csv').open(encoding='utf-8',newline='') as f:
            for a in csv.DictReader(f):
                groups[int(a['id']),round(float(a['mass_g']),8)].append(a)
        def make_case(row,records,index):
            a=max(records,key=lambda r:(r['code']==row['preferred_code'],r['mass_proxy']=='0',
                                        r['current']=='1',r['named']=='1',r['dynamic']=='1'))
            q=dict(row,case_id=index,label=a['label'],preferred_code=a['code'],aliases=len(records),
                   mass_basis=a['mass_basis'],mass_g=float(a['mass_g']),mass_proxy=a['mass_proxy']=='1')
            for k in ['dynamic','named','current','tilt','stress']:
                q[k]=any(r[k]=='1' for r in records)
            q['selected']=q['dynamic'] or q['named']
            return q
        main=[make_case(r,groups.pop((r['id'],round(r['mass_g'],8))),r['id']) for r in self.rows[:self.n_base]]
        for (i,_),sources in sorted(groups.items()):
            main.append(make_case(self.rows[i],sources,len(main)))
        for row in self.rows[self.n_base:]:
            main.append(dict(row,case_id=len(main)))
        return main

    def write_case_index(self):
        fields='case_id id mass_g mass_proxy mass_basis preferred_code label shape width_mm thickness_mm length_mm selected named dynamic tilt current stress aliases'.split()
        with (self.base/f'cases_{STAMP}.csv').open('x',encoding='utf-8',newline='') as f:
            out=csv.DictWriter(f,fieldnames=fields)
            out.writeheader()
            for r in self.cases:
                out.writerow({k:int(r[k]) if k in BOOLS else r[k] for k in fields})
        indices={(r['id'],round(r['mass_g'],8)):r['case_id'] for r in self.cases}
        with (self.base/f'aliases_{STAMP}.csv').open('x',encoding='utf-8',newline='') as f, \
            (self.base/f'crosswalk_{STAMP}.csv').open(encoding='utf-8',newline='') as original:
            self._write_aliases(f,original,indices)

    @staticmethod
    def _write_aliases(f,original,indices):
        fields='case_id id code origin mesh_id label mass_g mass_proxy crosswalk_line'.split()
        out=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
        out.writeheader()
        for n,r in enumerate(csv.DictReader(original),start=2):
            cid=indices[int(r['id']),round(float(r['mass_g']),8)]
            out.writerow(dict(r,case_id=cid,crosswalk_line=n))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--id',type=int)
    ap.add_argument('--selected',action='store_true',help='Print the prior dynamic and named subset')
    ap.add_argument('--extended',action='store_true',help='Include the independent escapement sizes')
    options=ap.parse_args()
    lib=Catalog(extended=options.extended)
    if options.id is not None:
        print(json.dumps(lib.rows[options.id],indent=2))
        print(json.dumps(lib.aliases(options.id),indent=2))
    elif options.selected:
        for row in lib.selected:print(json.dumps(row))
    else:
        print(len(lib.rows),'canonical shapes,',len(lib.selected),'selected,',
              sum(r['tilt'] for r in lib.rows),'in the tilt tests,',len(lib.cases),'geometry and mass cases')


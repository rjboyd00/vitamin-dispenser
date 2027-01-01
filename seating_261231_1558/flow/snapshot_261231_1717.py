"""Export stored 16-trial blocks to a portable gzip CSV, and verify the reconstructed data."""
import csv, gzip, json, sqlite3, sys, zlib
from contextlib import closing
from datetime import datetime
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
meta=json.loads((ROOT/'manifest_261231_1625.json').read_text())
designs=list(meta['designs'])
dtype=np.dtype([tuple(r) for r in meta['fields']])
loads=meta['loads']
block=meta['block']
names=['block_id','case_id','design','load','round_zero_based',*dtype.names,'cause_label',*meta['events']]

def export(path):
    dest=ROOT/datetime.now().strftime('trials_%y%m%d_%H%M.csv.gz')
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('begin')
        total=db.execute('select trials from heartbeat').fetchone()[0]
        records=db.execute('select id,data from shots order by id').fetchall()
    assert total==len(records)*len(loads)*block
    cases=set()
    with gzip.open(dest,'xt',newline='') as handle:
        writer=csv.writer(handle)
        writer.writerow(names)
        for idx,blob in records:
            q,j=divmod(idx,len(designs))
            r,c=divmod(q,meta['cases'])
            cases.add(c)
            rows=np.frombuffer(zlib.decompress(blob),dtype=dtype).reshape(len(loads),block)
            for load,group in zip(loads,rows):
                for offset,row in enumerate(group):
                    flags=[(int(row['events'])>>k)&1 for k in range(len(meta['events']))]
                    writer.writerow([idx,c,designs[j],load,r*block+offset,*row.tolist(),meta['causes'][row['cause']],*flags])
    with gzip.open(dest,'rt',newline='') as handle:
        reader=csv.DictReader(handle)
        for idx,blob in records:
            restored=[]
            for i in range(len(loads)*block):
                row=next(reader)
                b=int(row['round_zero_based'])//block
                assert (b*meta['cases']+int(row['case_id']))*len(designs)+designs.index(row['design'])==idx
                assert loads.index(row['load'])*block+int(row['round_zero_based'])%block==i
                restored.append(tuple(int(row[k]) for k in dtype.names))
            assert np.array(restored,dtype=dtype).tobytes()==zlib.decompress(blob)
        assert next(reader,None) is None
    print(dest.name,total,'verified trials across',len(cases),'cases')
if __name__=='__main__':
    export(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'runs_261231_1625.sqlite')

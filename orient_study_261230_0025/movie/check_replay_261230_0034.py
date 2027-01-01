"""Check matched first-command records against the completed comparison table."""
import csv,json,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
folder=Path(sys.argv[1])
report=json.loads(next(folder.glob('match_*.json')).read_text())
arch=root/'results'/report['archive']
config=json.loads(next(arch.glob('config*.json')).read_text())
with next(arch.glob('cycles*.csv')).open() as h:
    rows=list(csv.DictReader(h))
for design,ref in zip(report['arms'],report['rows']):
    key=design.split('.')[-1].lower()
    row,=[r for r in rows if (r['design'],r['seed'],r['turn'],r['pill'])==(design,ref['seed'],'1',ref['pill'])]
    assert ref==row
    cfg,=[c for c in config['configs'] if (c['name'],c['pill'])==(row['design'],row['pill'])]
    with np.load(next(folder.glob(key+'_*.npz')),allow_pickle=False) as f:
        assert json.loads(str(f['config']))==cfg
        assert json.loads(str(f['row']))==row
        assert len(f['time'])==len(f['angle'])==len(f['rot'])==len(f['xyz'])==len(f['offset'])
        assert np.allclose(np.diff(f['time'])[:-1],.005)
        assert np.allclose(f['time'][-1],float(row['end']))
        ids=np.where((f['xyz'][:,:,2]<-32).any(axis=0))[0]
        assert set(ids)==set(map(int,row['exits'].split()))
        assert len(ids)==int(row['drops'])
        print(design,ref['pill'],ref['seed'],len(row),'matching fields',len(f['time']),'samples',row['status'],len(ids),'out')
print('Starting samples in common through loading onset',report['frames_equal_through_pause'])

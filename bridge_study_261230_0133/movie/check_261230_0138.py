"""Check the selected illustrative first-turn traces against both simulation archives."""
import csv,json,sys
from pathlib import Path
import numpy as np

folder=Path(sys.argv[1])
root=Path(__file__).resolve().parents[1]
report=json.loads(next(folder.glob('match_*.json')).read_text())
runs=[]
for j,key in enumerate(['control','active']):
    archive=root/'results'/report['archives'][j]
    config=json.loads(next(archive.glob('config*.json')).read_text())
    design=report['arms'][j]
    with next(archive.glob('cycles*.csv')).open() as h:
        row,=[r for r in csv.DictReader(h) if (r['design'],r['seed'],r['turn'],r['pill'])==
             (design,str(report['seed']),'1',report['pill'])]
    cfg,=[c for c in config['configs'] if (c['name'],c['pill'])==(design,report['pill'])]
    with np.load(next(folder.glob(key+'_*.npz')),allow_pickle=False) as f:
        assert json.loads(str(f['config']))==cfg
        assert report['rows'][j]==json.loads(str(f['records']))==[row]
        t,q,xyz,rot,bars=(f[k] for k in ('time','q','xyz','rot','bars'))
    assert len(t)==len(q)==len(rot)==len(xyz)==len(bars)
    assert np.allclose(np.diff(t)[:-1],.005)
    assert abs(t[-1]-float(row['end']))<=1.e-6
    ids=np.where((xyz[:,:,2]<-32).any(axis=0))[0]
    assert set(ids)==set(map(int,row['exits'].split()))
    assert len(ids)==int(row['drops'])
    for k,tool in enumerate(cfg['tools']):
        if not tool:
            assert not np.count_nonzero(bars[:,k])
            continue
        expected=np.asarray(tool['ends']).reshape(2,3)+q[:,k+1,None,None]*np.array(tool['axis'])
        if k==1 and cfg['stop']=='hoist':expected[:,:,2]+=q[:,3,None]
        err=min(abs(bars[:,k]-expected).max(),abs(bars[:,k,::-1]-expected).max())
        assert err<1.e-5
        print('Bar',k+1,'peak endpoint discrepancy',err,'mm')
    print(design,row['pill'],row['seed'],len(row),'matching fields',len(t),'samples',row['status'],len(ids),'out')
    runs.append((t,xyz,rot,row))
n=report['identical_initial_frames']
for k in range(3):assert np.array_equal(runs[0][k][:n],runs[1][k][:n])
assert runs[0][0][n-1]>=float(runs[1][3]['pause'])
print(n,'shared consecutive initial frames')

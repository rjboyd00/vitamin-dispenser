"""Verify the supplied transfer traces against the archived comparison and event definitions."""
from pathlib import Path
import csv,json,sys
import numpy as np

HERE=Path(__file__).resolve().parent
ARCH=HERE.parent/'results'/'follow_261230_0202'
cfg=json.loads(next(ARCH.glob('config*.json')).read_text())
with next(ARCH.glob('cycles*.csv')).open() as stream:
    rows=list(csv.DictReader(stream))

folder=Path(sys.argv[1])
starts=[]
for name,tag in [('high','control'),('G140','candidate')]:
    ref,=[r for r in rows if (r['design'],r['pill'],r['seed'],r['turn'])==(name,'BH1','8202','1')]
    c,=[it for it in cfg['configs'] if it['name']==name and it['pill']=='BH1']
    with np.load(next(folder.glob(tag+'_*npz')),allow_pickle=False) as z:
        assert json.loads(str(z['row']))==ref and json.loads(str(z['config']))==c
        t,x,R=z['time'],z['xyz'],z['rot']
        assert np.allclose(np.diff(t)[:-1],.005)
        assert abs(t[-1]-float(ref['end']))<=.000001
        assert np.allclose(R@R.swapaxes(-1,-2),np.eye(3))
        starts.append((x[0],R[0]))
        close=z['close_t']
        assert abs(float(ref['pause'])+c['dwell']-close)<.000001
        entered=json.loads(ref['at_close'])
        assert sorted((e['center'],k) for k,e in entered.items() if 'center' in e)[:2]==[(entered[k]['center'],k) for k in ('0','2')]
        time=entered['0']['center']
        i=np.searchsorted(t,time)
        assert x[i-1,0,1]<-c['lane']/2<=x[i,0,1]
        lead=np.degrees(np.arccos(np.abs(z['close_rot'][[0,2],1,2])))
        candidate=int(ref['candidate'])
        assert candidate in (0,2) and abs(lead[candidate//2]-float(ref['candidate_deg']))<.00051
        ids=np.where((x[:,:,2]<-32).any(axis=0))[0]
        assert len(ids)==int(ref['drops']) and set(ids)==set(map(int,ref['exits'].split()))
        print(name,len(ref),'fields',len(t),'samples, closure angles',lead,'exits',list(ids))
for a,b in zip(*starts):
    assert np.array_equal(a,b)
print('Identical initial positions and orientations')

"""Regenerate a visually informative disagreement from the frozen confirmation set."""
from confirmation_261230_1114 import fresh
from model_261230_1112 import run,Setting,stamp,DATA,ROOT
from pathlib import Path
import csv,numpy as np

def regenerate():
    here = Path(__file__).resolve().parent
    pack = next(x for x in fresh() if x['seed']==97513 and x['pill']=='size00')
    design = 'G140-L04'
    arch = list(csv.DictReader((ROOT/'results'/'confirmation_261230_1114.csv').open()))
    now = stamp()
    starts=[]
    for dt,label in [(25,'full'),(12.5,'half')]:
        out=here/f'trace_{label}_{now}.csv'
        assert not out.exists()
        rows=run((design,pack,'fresh',Setting(us=dt)),trace=out)
        old=[r for r in arch if r['pill']=='size00' and r['seed']=='97513' and r['design']==design and float(r['us'])==dt]
        assert len(old)==len(rows)
        for a,b in zip(old,rows):
            assert a=={k:str(v) for k,v in b.items()}
        trace=np.loadtxt(out,delimiter=',')
        assert np.allclose(np.diff(trace[:,0]),.005)
        starts.append(trace[0])
        frames=trace[:,2:].reshape(len(trace), -1,6)
        print(label,len(old),len(old[0]),len(trace),[r['status'] for r in rows])
        ids=np.where((frames[:,:,2]<=-32).any(axis=0))[0].tolist()
        assert ids==[r['exited'] for r in rows if r['drops']]
        print('exits',[(i,trace[np.where(frames[:,i,2]<=-32)[0][0],0]) for i in ids])
        r=rows[0]
        j=int(np.argmin(abs(trace[:,0]-r['closure_s'])))
        print('close',r['closure_s'],trace[j,0], frames[j,:4])
    assert np.array_equal(*starts)
    print(DATA['configs'][design]['size00'])
if __name__=='__main__':regenerate()

"""Re-run a selected matched pair, check the archived base, and save exact 5 ms poses."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,argparse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from feed_261230_1530 import run,shape,motion,BASE,DATA,ARCHIVE,LAWS,ROOT,np,json,csv,stamp
def read_group(path,case,pack,law,us):
    with path.open() as f:
        return [r for r in csv.DictReader(f) if r['signature']==pack['signature'] and r['design']==case and r['case']==law and float(r['us'])==us]
def serial(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x))
def replay(case,pack,law,us,n):
    with TemporaryDirectory(dir=HERE) as d:
        f=Path(d)/'poses.csv'
        task=(case,pack,law,us,n)
        rows=run(task,trace=f)
        data=np.loadtxt(f,delimiter=',')
    assert data.shape[1]==10+6*len(pack['q'])
    assert np.allclose(np.diff(data[:,0]),.005)
    if case=='reference':
        old,=(ROOT/'input').glob('extended_*.csv')
        records=read_group(old,BASE,pack,law,us)
        assert len(records)>=len(rows)
        for x,y in zip(rows,records):
            bad=[k for k in x.keys()&y.keys()-{'design','cycles'} if str(x[k])!=y[k]]
            assert not bad,(x['turn'],bad)
        print('Baseline matched the archive',len(rows),flush=True)
    else:
        # The author-supplied controller logs the commanded poses only. Verify
        # that this diagnostic callback does not change the numerical result.
        assert rows==run(task)
    print(case,[(a['turn'],a['status'],a['drops'],a['lead'],round(a['yaw'],2),round(a['overlip'],2)) for a in rows],flush=True)
    c=DATA['configs'][BASE][pack['pill']]
    meta=dict(config=c,case=case,pill=pack['pill'],seed=pack['seed'],law=law,params=LAWS[law],us=us,cycles=n,
        signature=pack['signature'],rows=rows,solids=shape(case,pack['drum']),motion=motion(case))
    return json.dumps(meta,default=serial),data
def capture(moving,pill,seed,law,us,n):
    pack,=[p for p in ARCHIVE if p['pill']==pill and p['seed']==seed]
    out={}
    for mode,case in [('base','reference'),('steps',moving)]:
        out[mode+'_meta'],out[mode+'_path']=replay(case,pack,law,us,n)
    assert np.array_equal(out['base_path'][0,:-8],out['steps_path'][0,:-8])
    path=HERE/f'trajectories_{stamp()}.npz'
    with path.open('xb') as f:np.savez_compressed(f,**out)
    print(path)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('moving')
    p.add_argument('--pill',default='BK1')
    p.add_argument('--seed',type=int,default=120606)
    p.add_argument('--law',default='low23')
    p.add_argument('--step',type=float,default=12.5)
    p.add_argument('--turns',type=int,default=2)
    a=p.parse_args()
    capture(a.moving,a.pill,a.seed,a.law,a.step,a.turns)

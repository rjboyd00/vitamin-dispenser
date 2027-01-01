"""Two passive, Y-aligned chute sections. Only the start height of both X tapers changes."""
import csv, json, sys, os
from datetime import datetime
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT/'source'))
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[name]='1'
from active_261230_0134 import ActiveTrial, one, mj, np
from fresh_261230_0138 import FRESH

REF=ROOT/'results'/'fresh_261230_0137'
HEIGHT={'track':37, 'V':27, 'U':44}
def variant(cfg, kind):
    w=cfg['right'][0][0]
    z=HEIGHT[kind]
    c=dict(cfg, groove=kind,left=[[-w,0],[-w,z],[-16,52]], right=[[w,0],[w,z],[16,52]])
    if kind=='track':
        assert all(c[k]==v for k,v in cfg.items())
    else:
        c.update(name='still.'+kind, chute=kind)
    return c

class QueueTrial(ActiveTrial):
    def radial(self):
        row=super().radial()
        row['groove']=self.cfg['groove']
        # End of dwell, before the closing motion. Rank by current center Z.
        ids=[i for i in np.argsort(self.s.q[:,2]) if i not in self.departed][:4]
        assert len(ids)==4
        row['queue']=0
        prefix=bool(row['seated'] and ids[0]==row['candidate'])
        for rank,i in enumerate(ids,1):
            x,y,z=self.s.q[i,:3]
            deg=self.axis(i)
            if self.reached:
                prefix=bool(prefix and deg<=15 and z<=45 and abs(x)<=self.cfg['right'][0][0]
                            and abs(y)<=self.cfg['lane']/2)
                row['queue']+=int(prefix)
            for k,v in zip(('x','y','z','angle'),(x,y,z,deg)):
                row[f'{k}{rank}']=round(float(v),4) if self.reached else ''
        if self.reached:
            assert row['lowest_id']==ids[0] and row['angle1']==row['lowest_deg']
        else:
            row['queue']=''
        return row

def main():
    start=monotonic()
    spec=json.loads(next(REF.glob('config*.json')).read_text())
    assert (spec['engine'],spec['python'],spec['numpy'])==(mj.__version__,sys.version.split()[0],np.__version__)
    base=[c for c in spec['configs'] if c['name']=='still.free']
    assert [c['pill'] for c in base]==FRESH
    seeds=list(range(int(sys.argv[1]),int(sys.argv[2])+1))
    assert seeds and set(seeds)<=set(spec['seeds'])
    variants=[variant(c,k) for c in base for k in HEIGHT]
    jobs=[(c,s,2,QueueTrial) for s in seeds for c in variants]
    np.random.default_rng(33).shuffle(jobs)
    with next(REF.glob('cycles*.csv')).open() as f:
        archive={(r['pill'],int(r['seed']),int(r['turn'])):r for r in csv.DictReader(f)
                 if r['design']=='still.free' and int(r['seed']) in seeds and int(r['turn'])<=2}
    starts={k[:2]:r['start_signature'] for k,r in archive.items()}
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    target=HERE/f'groove_cycles_{stamp}.csv'
    with (HERE/f'groove_config_{stamp}.json').open('x') as f:
        json.dump(dict(spec,seeds=seeds,configs=variants,turns=2),f,indent=2)
    print(target,len(jobs),'starts',flush=True)
    turns=0
    with ProcessPoolExecutor(max_workers=4) as pool, target.open('x', newline='') as f:
        for j,seq in enumerate(pool.map(one,jobs),1):
            for row in seq:
                k=row['pill'],row['seed'],row['turn']
                assert row['start_signature']==starts[k[:2]]
                if row['groove']=='track':
                    old=archive.pop(k)
                    diff={name:(v,old[name]) for name,v in row.items() if name in old and str(v)!=old[name]}
                    assert not diff,(k,diff)
                if not turns:
                    writer=csv.DictWriter(f,fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                turns+=1
            f.flush()
            if j%12==0:print(j,turns,'turns',round(monotonic()-start,1),'s',flush=True)
    assert not archive
    print('All starts and shared track outcomes matched.',flush=True)

if __name__=='__main__':
    main()

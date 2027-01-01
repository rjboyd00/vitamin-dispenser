"""Render inputs for bottle 318. Check against the independent stored runs."""
from pulse_261229_1649 import *
def capture(seed):
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    folder=ROOT/'results'/f'comparison_{stamp}'
    folder.mkdir()
    start=load(BASE,seed)
    configs=[]
    rows=[]
    for label,experiment,kind in [('original','paired_261229_1650',Run),('pause_long','timing_261229_1649',PulseRun)]:
        cfg=profile(experiment,label)
        configs.append(cfg)
        fn=folder/f'{label}_s{seed}_{stamp}.npz'
        data=kind(cfg,seed,start,fn).run(5)
        source=next((ROOT/'results'/experiment).glob('cycles_*.csv'))
        expected=[r for r in csv.DictReader(source.open()) if int(r['seed'])==seed and r['variant']==label]
        assert len(data)==len(expected)
        for row,original in zip(data,expected):
            for k in ('stock','drops','angle','pinch50_ms','status','end'):
                assert str(row[k])==original[k],(label,k,row[k],original[k])
        with np.load(fn) as inputs:
            assert np.isfinite(inputs['xyz']).all()
            assert len(inputs['time'])==len(inputs['axis']) and np.allclose(np.linalg.norm(inputs['axis'],axis=2),1)
            assert ((inputs['xyz'][:,:,2]<-32).any(axis=0)).sum()==sum(r['drops'] for r in data)
        rows.extend(data)
    with (folder/f'cycles_{stamp}.csv').open('x',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (folder/f'config_{stamp}.json').write_text(json.dumps(dict(configs=configs,seeds=[seed],cycles=5),indent=2))
    print(folder,len(start),len(rows))
if __name__=='__main__':capture(318)

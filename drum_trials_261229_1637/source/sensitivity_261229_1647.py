"""One-factor comparisons, identical initial capsule positions per seed."""
from confirm_261229_1647 import *
def one(job):
    configs,seed=job
    packing=load(BASE,seed)
    return [Run(c,seed,packing).run(1)[0] for c in configs]

if __name__=='__main__':
    seeds=list(range(101,117))
    scenarios={'base':{},'grip15':{'mu':.15},'grip45':{'mu':.45},'finer':{'step':.00025},'less_torque':{'torque':.006},'more_torque':{'torque':.024}}
    configs=[dict(c,**{}) | patch | {'name':c['name']+'_'+name} for c in chosen()[::3] for name,patch in scenarios.items()]
    folder=ROOT/'results'/datetime.now().strftime('sensitivity_%y%m%d_%H%M')
    folder.mkdir()
    stamp=folder.name[-11:]
    (folder/f'config_{stamp}.json').write_text(json.dumps(dict(seeds=seeds,cycles=1,configs=configs,packing=BASE,engine=mj.__version__,numpy=np.__version__),indent=2))
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=[r for data in pool.map(one,[(configs,s) for s in seeds]) for r in data]
    with (folder/f'cycles_{stamp}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(folder,len(rows),flush=True)

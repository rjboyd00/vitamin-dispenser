"""Test a higher Newton iteration cap without changing initial fills or tolerance."""
from confirm_261229_1837 import (ContactAudit,ROOT,BASE,load,mj,np,datetime,json,csv,time,
                                 designs,ProcessPoolExecutor)
def options():
    return [dict(c,name=tag+'__'+c['name'],step=step,iterations=50)
            for tag,step in [('base',.0005),('half',.00025),('quarter',.000125)]
            for c in (designs()[0],designs()[3])]
def trial(seed):
    init=load(BASE,seed)
    rows=[]
    for cfg in options():
        s=ContactAudit(cfg,seed,init)
        for m in (s.fixed,s.moving):
            if m:m.m.opt.iterations=cfg['iterations']
        rows.extend(s.run(1))
    return rows
if __name__=='__main__':
    seeds=list(range(801,821))
    path=ROOT/'results'/datetime.now().strftime('solver_%y%m%d_%H%M')
    path.mkdir()
    doc=dict(configs=options(),seeds=seeds,cycles=1,engine=mj.__version__,numpy=np.__version__)
    (path/f'config_{path.name[-11:]}.json').write_text(json.dumps(doc,indent=2))
    print(path,flush=True)
    start=time.time()
    with ProcessPoolExecutor(max_workers=7) as pool:
        rows=[r for records in pool.map(trial,seeds) for r in records]
    with (path/f'cycles_{path.name[-11:]}.csv').open('x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
    print(len(rows),'attempts',round(time.time()-start,1),'s',flush=True)

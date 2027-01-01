"""Development screen, plus a held-out mesh and time-step panel. Results are paired, never pooled as IID."""
from cassette_261231_1737 import *
import multiprocessing as mp,random,hashlib
from datetime import datetime
from collections import Counter
# Deliberately includes early cases with incomplete follower clearance and slow release.
DEV=[131,6020,4,134,2074,473,3661,12519,44,188,4006,10453,10266,7855,4052,12528,2580,2639,5939,12504,12505,12506,12510,12590]
TEST=[i for i in sorted(range(len(lib.cases)),key=lambda i:hashlib.sha256(f'fixed-case-list-17042-{i}'.encode()).hexdigest()) if i not in DEV][:48]
BASE=(6,.10,.060,.38,.83,30,.23)
# (mm, N, s, fraction of pill length under shoe, contact coefficient, angle, floor friction)
OPTIONS={
 'reference':BASE,'wide6':(6,.10,.060,.54,.83,30,.23),'slow6':(6,.10,.11,.38,.83,30,.23),
 'long8':(8,.10,.06,.38,.83,30,.23),'slow8':(8,.10,.11,.38,.83,30,.23),
 'fast8':(8,.10,.04,.38,.83,30,.23),'soft8':(8,.05,.11,.38,.83,30,.23),
 'firm8':(8,.16,.11,.38,.83,30,.23),'wide8':(8,.10,.11,.54,.83,30,.23),
 'gentle8':(8,.10,.11,.54,.83,23,.23),'steep8':(8,.10,.11,.54,.83,39,.23),
 'grip8':(8,.10,.11,.54,1.05,30,.23),'slip8':(8,.10,.11,.54,.5,30,.23),
 'wide10':(10,.10,.14,.54,.83,30,.23),'firm10':(10,.16,.14,.54,.83,30,.23),
 'grip10':(10,.10,.14,.54,1.05,30,.23),'gentle10':(10,.1,.14,.54,.83,23,.23),
 'wide12':(12,.10,.16,.54,.83,30,.23),'wide6slow':(6,.10,.11,.54,.83,30,.23),
 'fast6':(6,.10,.04,.38,.83,30,.23)}
def job(args):
    case,options,base,reps,dt,offset,variant,queue=args
    if queue:
        from tandem_261231_1740 import Tandem as Fixture
    else:Fixture=Cassette
    rows=[]
    for code in options:
        stroke,load,draw,shoe,grip,angle,track=OPTIONS[code]
        if variant=='slick':grip,track=.5,.30
        if variant=='rough':grip,track=.83,.36
        fixture=Fixture(case,dt=dt,shoe=shoe,grip=grip,angle=angle,track=track,shift=offset)
        for rep in range(reps):
            seed=base+10000*case+rep
            out,_=fixture.run(seed,stroke,load=load,draw=draw)
            rows.append([case,fixture.id,seed,code,dt,offset,variant,int(queue),out['code'],*[f'{out[k]:.7g}'for k in FIELDS]])
    return rows
def run(tag,jobs,workers):
    start=time.time()
    path=HERE/datetime.now().strftime(tag+'_%y%m%d_%H%M.csv.gz')
    count=Counter();clean=Counter()
    with gzip.open(path,'xt',newline='')as file,mp.get_context('spawn').Pool(workers)as pool:
        w=csv.writer(file);w.writerow(['case','row','seed','option','dt','offset','variant','third','code',*FIELDS])
        for j,rows in enumerate(pool.imap_unordered(job,jobs),1):
            for r in rows:
                assert float(r[10])<1e-5 and int(r[8])!=-4
                w.writerow(r);count[r[3]]+=1;clean[r[3]]+=int(r[-1])
            if j%12==0:print(j,round(time.time()-start,2),sum(count.values()),flush=True)
        print(path.name,[(c,v,count[c]) for c,v in clean.most_common()])
if __name__=='__main__':run('development',[(c,list(OPTIONS),561300000,6,.00025,0,'nominal',False)for c in DEV],4)

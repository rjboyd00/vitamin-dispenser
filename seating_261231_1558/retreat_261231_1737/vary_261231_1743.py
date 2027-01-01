"""Three independent starts per modeled case, each with a paired, independently perturbed lot and cassette."""
from calibrated_261231_1743 import *
from datetime import datetime
import random,multiprocessing as mp
def test(case):
    rows=[]
    for rep in range(3):
        seed=1300000000+case*1000+rep
        delta=np.random.default_rng(seed+100000000).uniform(-.10,.10,6)
        for plan in (7,10):
            a=Calibrated(case,angle=23,shoe=.54,plan=plan,delta=delta)
            r,_=a.run(seed,8,draw=.110)
            rows.append([case,a.id,seed,plan,*[f'{v:.7g}'for v in delta],int(r['code']),*[f'{r[k]:.7g}'for k in FIELDS]])
    return rows
def main():
    order=list(range(len(lib.cases)))
    random.Random(6087).shuffle(order)
    path=HERE/datetime.now().strftime('variation_%y%m%d_%H%M.csv.gz')
    start=time.time();total=np.zeros(2,int)
    with gzip.open(path,'xt',compresslevel=2,newline='')as file,mp.get_context('spawn').Pool(6)as pool:
        w=csv.writer(file)
        w.writerow(['case','row','seed','plan','errL','errW','errH','lotL','lotW','lotH','code',*FIELDS])
        for j,rows in enumerate(pool.imap_unordered(test,order,chunksize=4),1):
            for r in rows:
                assert float(r[12])<=1.e-5 and r[10]!=-4
                w.writerow(r)
                total[int(r[3]==10)]+=int(r[-1])
            if j%300==0 or j==len(order):print(path.name,j,j*6,round(time.time()-start,1),total,flush=True)
if __name__=='__main__':main()

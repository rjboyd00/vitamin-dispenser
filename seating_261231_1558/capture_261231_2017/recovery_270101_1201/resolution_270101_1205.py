"""Four identical starts across three earlier drum assemblies and three time steps. No retuning."""
from drums_270101_1204 import *
from concurrent.futures import ThreadPoolExecutor
named=[2074,3661,12519,12504,12505,12506,473,9013]
def trial_drum(job):
    c,j,us=job
    origin=None
    out=[]
    for key0 in ARMS:
        s=setup(c,key0,'pile',j,us*1e-6)
        number=seed(c,'pile',j);start=s.launch(number,'pile')
        if origin is None:origin=start
        assert np.array_equal(origin,start)
        code,tr,stats=s.motion(number,'pile')
        assert np.array_equal(tr[0,-35:].reshape(5,7),start)
        x=score(s,code,tr,stats)
        if us==250 and c!=9013:
            with closing(read()) as conn:
                assert x.tobytes()==single(conn,c,NAMES.index(key0),'pile',j).tobytes()
        rec=decode(x)
        out.append(dict(case=c,shape=catalog().cases[c]['shape'],name=catalog().cases[c]['label'],
                       rep=j+1,seed=number,us=us,arm=key0,pose=hashlib.sha256(start.tobytes()).hexdigest()[:16],**rec))
    return out
if __name__=='__main__':
    catalog()
    jobs=[(c,r,t)for t in [250,125,62.5]for c in named for r in range(4)]
    rows=[]
    with ThreadPoolExecutor(3)as pool:
        for i,z in enumerate(pool.map(trial_drum,jobs)):
            rows.extend(z)
            if (i+1)%8==0:print(i+1,flush=True)
    table(rows,'resolution_270101_1205.csv')


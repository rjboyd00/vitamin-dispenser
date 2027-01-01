"""Read only the first four historical drum repeats available for all three assemblies."""
import csv,sys,hashlib
from pathlib import Path
from contextlib import closing
from collections import Counter
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent.parent/'flow'))
from campaign_261231_1625 import *
ARMS=['line-wing','line-stock-bare','line-matched']
def table(rows,filename):
    with (folder/filename).open('x')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read_snapshot():
    p=folder/'drums_270101_1204.csv'
    if p.exists():
        with p.open()as f:return list(csv.DictReader(f))
    with closing(read())as db:
        db.execute('begin')
        seen=[set()for x in ARMS]
        for idx, in db.execute('select id from shots'):
            c,d,b=unpack(idx)
            if b==0 and NAMES[d] in ARMS:seen[ARMS.index(NAMES[d])].add(c)
        ids=sorted(set.intersection(*seen));rows=[]
        assert BLOCK==4
        for i in ids:
            body=catalog().cases[i]
            for load in LOADS:
                for rep in range(BLOCK):
                    for key in ARMS:
                        r=decode(single(db,i,NAMES.index(key),load,rep))
                        rows.append(dict(case=i,label=body['label'],geometry=body['vertex_sha256'],shape=body['shape'],
                                   load=load,round=rep+1,seed=seed(i,load,rep),arm=key,**r))
        db.rollback()
    table(rows,p.name)
    return read_snapshot()
def count(g):
    numeric=[x['outcome']=='numerical'for x in g]
    n=[int(x['exits']) for k,x in enumerate(g)if not numeric[k]]
    assert all(x['double']==str(int(x['exits'])>1)for x in g)
    return dict(attempts=len(g),numerical=sum(numeric),zero=n.count(0),one=n.count(1),
             multiple=sum(z>1 for z in n),strict=sum(x['success']=='True' for x in g),
             multi_no_warning=sum(x['double']=='True' and x['pinch_flag']==x['overlap_flag']==x['escaped']=='False' for x in g))
def main():
    r=read_snapshot();views=[]
    assert len(r)==len(set(x['case']for x in r))*4*len(LOADS)*len(ARMS)
    print('models',len({x['case']for x in r}),'meshes',len({x['geometry']for x in r}),Counter(x['shape']for x in r[::48]))
    for load in LOADS:
        for key in ARMS:
            z=[x for x in r if x['arm']==key and x['load']==load]
            c=count(z)
            views.append(dict(load=load,arm=key,**c))
            if load=='pile': print(key,c)
    table(views,'drum_totals_270101_1204.csv')
    for i in (2074,3661,12519,12504,12505,12506,473):
        choices=[setup(i,a,'pile',0) for a in ARMS]
        for j in range(4):
            poses=[s.launch(seed(i,'pile',j),'pile') for s in choices]
            assert np.array_equal(poses[0],poses[1]) and np.array_equal(poses[1],poses[2])
        print(i,[count([x for x in r if x['load']=='pile' and x['arm']==a and int(x['case'])==i])['multiple']for a in ARMS])
if __name__=='__main__':main()

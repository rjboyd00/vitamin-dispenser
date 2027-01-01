"""Sensitivity to halving the contact time constant for cup walls and bed."""
from catches_270101_1245 import *
def run(r):
    return trial(r,{'free':variants['free'],'shorter':variants['soft']},'270101_1252','short')
if __name__=='__main__':
    cases=[q for q in csv.DictReader(gzip.open(B/'screen_270101_1229.csv.gz','rt')) if q['arm']=='signal' and int(q['exits'])]
    with ThreadPoolExecutor(3) as pool,open(D/'stiffness_270101_1252.csv','w') as out:
        writer=None
        for data in pool.map(run,cases):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(data[0]));writer.writeheader()
            writer.writerows(data);out.flush()

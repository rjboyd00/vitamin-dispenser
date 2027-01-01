"""Repeat the parked trajectory across the whole C and D panels using the previous controller engine."""
from park_270101_1402 import *
def priorfile(panel):
    path=here/('local_270101_1319.csv.gz' if panel=='C' else 'fresh_270101_1319.csv.gz')
    with gzip.open(path,'rt')as f:return {r['seed']:r for r in csv.DictReader(f)if r['arm']=='local'}
prior=priorfile('C')|priorfile('D')
assert len(prior)==864
def linked(job):
    i,l,r,us,err=job
    models,off=(C,121000000)if us==62.5 else (D4,146000000)
    row,=simulate(job,[parked],models,off,replace(guarded,mode=4),Local)
    b=prior[str(row['seed'])]
    for k in 'case shape load rep us pose stress delay dx dz left_bias right_bias insert'.split():
        assert str(row[k])==b[k],k
    return [row]
if __name__=='__main__':
    jobs=plans(C,range(3))+plans(D4,range(3),31.25)
    np.random.default_rng(1416).shuffle(jobs)
    batch_run(jobs,'repeat_270101_1416.csv.gz',linked,5)


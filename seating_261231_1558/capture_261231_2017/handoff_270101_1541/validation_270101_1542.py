"""Save each complete model sweep separately so a second sweep can be recovered independently."""
from join_270101_1542 import *
if __name__=='__main__':
    rep=int(sys.argv[1]);assert rep in (0,1)
    jobs=plans(group17,[rep],31.25)
    np.random.default_rng(34338+rep).shuffle(jobs)
    def trial(job):return compare(job,[baseline,shallow,flush],591000000,impl=Motion)
    run_batch(jobs,D/f'fresh{rep}_270101_1542.csv.gz',trial,4)

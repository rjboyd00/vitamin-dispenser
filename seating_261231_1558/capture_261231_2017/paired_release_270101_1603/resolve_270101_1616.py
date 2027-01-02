"""Complete the finer integration on the same models, loads and starts as the coarse screen."""
from compare_270101_1605 import *
if __name__=='__main__':
    jobs=plans(group17,[1,2],31.25)
    np.random.default_rng(15881).shuffle(jobs)
    run_batch(jobs,CELL/'complete_270101_1616.csv.gz',paired,11)


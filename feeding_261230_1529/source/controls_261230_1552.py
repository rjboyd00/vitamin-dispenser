"""A locked-tooth control, a quiet bottle, and a finer time step for the two 1.5 mm designs."""
from feed_261230_1530 import TEST, jobs, batch
PAIR=['fixed_flush15','vslow15']
if __name__=='__main__':
    batch('quiet',jobs(PAIR,TEST,law='low23_quiet',us=12.5,n=5))
    batch('finer',jobs(PAIR,TEST,us=5,n=5))

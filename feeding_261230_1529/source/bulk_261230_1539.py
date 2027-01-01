from feed_261230_1530 import *
ACTIVE=['reference','locked','mm28','raise12','raise28','raise60','raise_lock','raise_smooth','raise_straight']
if __name__=='__main__':
    batch('bulk',[ (a,p,l,25,3) for p in ARCHIVE[60:84] for l in ('low23','low23_quiet') for a in ACTIVE],workers=6)

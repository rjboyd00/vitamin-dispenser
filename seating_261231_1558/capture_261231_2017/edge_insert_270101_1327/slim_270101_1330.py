"""Secondary narrower width for the thin subset, with no change to the seat or actuator."""
from edge_270101_1329 import *
class Slim(OnEdge):
    channel=4.90
slim=[i for i in cases if lib.cases[i]['shape']!='capsule'and np.ptp(lib.vertices(i),axis=0)[1]<=4.300001]
if __name__=='__main__':
    execute([(r,Slim,62.5)for r in old if r['rep']=='0'and int(r['case'])in slim],'slim_270101_1330.csv')

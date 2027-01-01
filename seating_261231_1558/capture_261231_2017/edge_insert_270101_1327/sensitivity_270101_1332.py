"""Refine the integration on the same nine favorable, skewed new-geometry starts."""
from edge_270101_1329 import *
from review_270101_1331 import read,skew
if __name__=='__main__':
    keys={q['seed'] for q in read('pilot_270101_1329.csv')if q['design']=='OnEdge' and skew(q)}
    assert len(keys)==9
    execute([(q,cls,31.25) for q in old if q['seed']in keys for cls in (Narrow,OnEdge)],'sensitivity_270101_1332.csv')

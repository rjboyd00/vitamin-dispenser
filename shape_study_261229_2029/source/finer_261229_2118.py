"""Half-step sensitivity on the first eight confirmatory fills per shape."""
from validate_261229_2118 import selections, run
if __name__=='__main__':
    fine=[[dict(c,step=.000125) for c in pair] for pair in selections()]
    run(fine,range(1301,1309),1,'fine',6)

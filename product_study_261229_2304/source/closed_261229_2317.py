"""Keep the original screen choices, but close the neck and require outlet crossings."""
from batch_261229_2305 import DATA,model,run,MODES
from refine_261229_2309 import bare,sensitivity,choose
from shared_rounds_261229_2314 import group
import sys

def sealed(groups):
    return [[dict(c,sealed=True) for c in row] for row in groups]

def start(tag):
    if tag=='rounds':
        run(sealed([group('far5'),group('adderall')]),range(2801,2811),2,'closedrounds',10)
    if tag=='matrix':
        groups=[[model(p,k) for k in MODES]+[bare(p)] for p in DATA]
        run(sealed(groups),range(2401,2413),2,'closedmatrix',12)
    if tag=='step':
        run(sealed([[model(p,m,step=.000125)] for p,m in choose().items()]),range(2401,2407),1,'closedstep',9)
    if tag=='sizes':
        run(sealed(sensitivity()),range(2601,2607),1,'closedsizes',10)
    if tag=='replay':
        run(sealed([[bare('far5'),model('far5','edge')]]),[2401],1,'closedreplay',1,True)

if __name__=='__main__':
    for tag in sys.argv[1:]:start(tag)

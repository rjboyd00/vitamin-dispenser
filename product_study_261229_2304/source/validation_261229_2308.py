"""Fresh paired bottle starts, all four variants, up to two commands each."""
from batch_261229_2305 import run,model,DATA,MODES
def groups():
    return [[model(p,m) for m in MODES] for p in DATA]
if __name__=='__main__':run(groups(),range(2401,2413),2,'validation',9)

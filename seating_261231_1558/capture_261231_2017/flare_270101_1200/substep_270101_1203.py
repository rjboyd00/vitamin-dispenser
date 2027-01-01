"""Step sensitivity analysis. The single layout is a paired numerical repeat."""
from shoulder_270101_1201 import *
def repeat(job):
    ref=evaluate(job,[rollers[0]])
    changes=run_shoulder(job)
    assert len({r['pose']for r in ref+changes})==len({r['unit']for r in ref+changes})==1
    for r in ref:
        for key in changes[0]:
            if key not in r:r[key]=''
    return ref+changes
if __name__=='__main__':
    sweep('substep_270101_1203.csv.gz',repeat,grid(62.5,[601]),3)

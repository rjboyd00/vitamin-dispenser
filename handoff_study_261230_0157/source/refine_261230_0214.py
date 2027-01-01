"""Third integration resolution. Preserve the packing and sensing clocks."""
from sensitivity_261230_0207 import FRESH, Sensitivity, change, experiment

DESIGNS = ('low', 'low-L04', 'G140', 'G140-L04')

if __name__ == '__main__':
    cases = []
    for k in DESIGNS:
        for p in FRESH:
            c = change(p, k, 'fine')
            c.update(step=.0000625, name=k+'.quarter', change='quarter')
            cases.append(c)
    experiment('refine', cases, [8601, 8602], 2, Sensitivity, 12)

"""Matched single-factor friction changes on the drum, then time-step sensitivity."""
from extend_261230_1445 import *
SUBSET=HOLD[:72]
def levels():
    # Use the 12.5 us reference and drum_smooth already in compare for context.
    return {f'e{round(e*100)}mu{round(m*100)}':setting(DRUM,(e,m,4000,.008))
       for e in [.40,.55] for m in [.25,.30,.40,.50,.60] if (e,m) not in {(.40,.25),(.55,.30)}}
def refine():
    return {k:choices()[k] for k in ('reference','drum_damped','drum_smooth')}
if __name__=='__main__':
    assert len(set(p['seed'] for p in SUBSET))==6
    batch('friction',trials(levels(),SUBSET,[12.5]),workers=5)
    batch('refine',trials(refine(),SUBSET[:48],[5]),workers=8)

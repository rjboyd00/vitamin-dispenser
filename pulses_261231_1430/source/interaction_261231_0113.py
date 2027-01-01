"""Inspect which observations survive refinement of the two exploratory interventions."""
from partial_261231_0112 import *
from port_261231_0112 import *
if __name__=='__main__':
    small=[x for x in LIGHT if x['seed']<=155404]
    batch('stress',jobs([WIDE],SENS,OFF,5,5)+jobs([CAND],small,OFF,5,5)
          +jobs([WIDE],SENS,ALT,12.5,5)+jobs([CAND],small,ALT,12.5,5),workers=5)

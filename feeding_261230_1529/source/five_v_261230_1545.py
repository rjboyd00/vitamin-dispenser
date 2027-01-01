"""Follow-up to the 3-command V screen, matched with the main comparison subset."""
from refine_261230_1540 import *
FIVE=['vslow3','vslow8','vslowwall8','vslow15','vslowlock','vslowwide','vfast8']
if __name__=='__main__':batch('vcheck',jobs(FIVE,SUB,us=12.5,n=5),workers=8)

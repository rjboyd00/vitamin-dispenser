"""Post-screen comparison on the same four blocks used in the shape and hopper follow-up."""
from profiles_261231_1446 import *
QUARTER=saw(8,.25,beta=115)
if __name__=='__main__':
    # The quarter pitch nomination is exploratory, following the offset comparison.
    execute('common',[SLIM,chosen(),QUARTER],MATCHED,workers=4)

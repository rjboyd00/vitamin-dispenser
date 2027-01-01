"""Secondary pitch control. No changes to nominees or tuning based on these runs."""
from pitchfilm_261231_1439 import *
if __name__=='__main__':
    # Quarter, half, and three-quarter pitch at fixed eight teeth vs. zero on identical starts.
    # Use previously unused layouts. Never include them in selection.
    execute('spacing',N8,EXTRA,workers=5)

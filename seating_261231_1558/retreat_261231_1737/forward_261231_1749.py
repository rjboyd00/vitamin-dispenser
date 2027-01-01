"""Full-library follow-up for the flat near shoe and original axial floor.
Chosen after observing the pressure panel. Estimates require a separate fresh check.
"""
from profile_261231_1748 import execute, lib
if __name__=='__main__':
    execute('forward',list(range(len(lib.cases))),3,['0_1_base'],1300000000,[(.00025,.83,.23)],workers=7)

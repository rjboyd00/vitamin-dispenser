"""Locked comparison against the ten-position arm of vary_261231_1743.
The stress panel excludes cases used for any previous fine tuning. The census reuses old seeds.
"""
from profile_261231_1748 import *
from challenge_261231_1739 import DEV,TEST

def panel():
    avoid={lib.cases[i]['id'] for i in challenge_cases()+DEV+TEST}
    rows={}
    for i,r in enumerate(lib.cases):
        if r['id'] not in avoid:rows.setdefault(r['id'],i)
    return random.Random(8134).sample(list(rows.values()),96)

if __name__=='__main__':
    execute('pressure',panel(),6,['0_0_base','0_1_base','0_1_side'],1775550000,
            [(.00025,.83,.23),(.00025,.50,.30),(.000125,.50,.30)],workers=6)
    execute('crossfeed',list(range(len(lib.cases))),3,['0_1_side'],1300000000,[(.00025,.83,.23)],workers=10)

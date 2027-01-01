"""Four of the 16 seed blocks used only for screening. Preserve 12 blocks for comparisons."""
from model_261230_1440 import *
from itertools import product

BASE='G140-L04'
SCREEN=[p for p in PACKS if p['seed']<=97504]
HOLD=[p for p in PACKS if p['seed']>97504]
ZONES={'ramp':'1','lip':'2','cover':'3','stop':'4','throat':'5','floor':'6','sides':'7','outer':'8',
       'chute':'123','pocket':'67','catch':'46','handoff':'4567','all':'12345678'}
CASES={'damped':(.40,.30,8000,.008),'grip':(.40,.60,8000,.008),'elastic':(.55,.60,4000,.016)}
def setting(z,law,u=25,cycles=2):
    e,mu,k,rr=law
    return Setting(zones=z,pad_e=e,pad_mu=mu,pad_k=k,pad_rr=rr,us=u,cycles=cycles)
def control():
    dest=batch('control',[(BASE,p,'control',Setting(us=u)) for u in (25,12.5) for p in SCREEN[:12]],workers=10)
    def key(r):return (r['pill'],int(r['seed']),float(r['us']),int(r['turn']))
    with (ROOT/'input/confirmation_261230_1114.csv').open() as f:
        orig={key(r):r for r in csv.DictReader(f) if r['design']==BASE and int(r['seed'])==97501 and float(r['us']) in (25,12.5)}
    with dest.open() as f:cur={key(r):r for r in csv.DictReader(f)}
    assert set(orig)==set(cur)
    for k,row in orig.items():
        diff=[field for field in row if field!='case' and row[field]!=cur[k][field]]
        assert not diff,(k,diff,[(row[a],cur[k][a]) for a in diff])
    print('Archived control field comparison passed',len(cur),flush=True)
def screen():
    tasks=[(BASE,p,'base',Setting()) for p in SCREEN]
    tasks.extend((BASE,p,label+'_'+where,setting(z,law)) for (label,law),(where,z),p in product(CASES.items(),ZONES.items(),SCREEN))
    return batch('screen',tasks,workers=12)
if __name__=='__main__':
    control()
    screen()

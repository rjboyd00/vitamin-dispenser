"""Loaded comparisons for both orientations. Confirm selected pairs on new matched piles."""
from profiles_261231_1446 import *
def mate(name):
    s=SAWS[name]
    return replace(s,profile='saw' if s.profile=='reverse' else 'reverse').tag
def regular(s):return s.profile in ('saw','reverse')
def best_single(data,names):
    # At equal clean and strict outcomes, prefer a higher rate of early arrivals.
    def key(a):
        g=data[(a,)]
        return (-sum(r['passed'] for r in g),-sum(r['strict'] for r in g),
                -sum(r['aligned'] for r in g),sum(r['stop'] for r in g),sum(r['press'] for r in g),a)
    return min(names,key=key)
def candidates():
    scored=runs('shapes')
    assert len(scored)==len(SUBSET)*len(SAWS)
    data=group(scored,'design')
    arms=[]
    def pair(tag):
        tag=mate(tag) if SAWS[tag].profile=='reverse' else tag
        if tag not in arms:arms.extend([tag,mate(tag)])
    # Include direct, unselected large vs standard reversals as well as the top screened designs.
    for n,h in [(2,6.),(3,4.5),(5,2.7)]:pair(Saw(n,height=h).tag)
    for selector in [lambda s:s.n==2,lambda s:s.n==3,lambda s:s.n>3,lambda s:s.gap!=2.8,lambda s:s.hz!=18]:
        pair(best_single(data,[a for a,s in SAWS.items() if regular(s) and selector(s)]))
    for n in [2,3,5]:
        arms.append(best_single(data,[a for a,s in SAWS.items() if not regular(s) and s.n==n]))
    return arms
def promote():
    arms=candidates()
    data=runs('profilepile')
    assert len(data)==len(arms)*6
    top=winner(data,[a for a in arms if regular(SAWS[a]) and SAWS[a].n<=3])
    curved=winner(data,[a for a in arms if not regular(SAWS[a])])
    return [Saw().tag,Saw(profile='reverse').tag,top,mate(top),curved]
if __name__=='__main__':
    arms=candidates()
    print('Development',arms,flush=True)
    batch('profilepile',jobs(arms,SAMPLE,OFF,25,6),workers=5)
    confirm=promote()
    print('New piles',confirm,flush=True)
    execute('profilecheck',confirm,MATCHED,workers=6)

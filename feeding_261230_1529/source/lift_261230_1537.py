"""Exploratory uphill transport screen, no follower load or shaker."""
from solo_261230_1536 import *
from channel_261230_1533 import cases,free
from itertools import product
from functools import lru_cache
def designs():
    for rise,teeth,mode,hz in product((5,11),(4,6,8),('opposed','stagger','sync'),(8,11,14,17,21)):
        key=f'u{rise}t{teeth}{mode}{hz}'
        cases[key]=replace(free,ry=2.7,rz=2.7,teeth=teeth,rise=rise,gap=-2.8,relief=3.6,
            phase=1 if mode=='sync' else -1,stagger=.5 if mode=='stagger' else 0,hz=hz)
        yield key
def scout(tag='lift'):
    tasks=[(n,pill,a,x,25) for n in designs() for pill in ['BA1','size00'] for a,x in [(0,0),(70,-1.4)]]
    dest=ROOT/'results'/f'{tag}_{stamp()}.csv'
    print(dest,len(tasks),flush=True)
    # Each shape is identical at different crank rates. Share the cached geometry.
    import solo_261230_1536 as solo
    def cache(k,dr):
        import re
        return walls(re.sub('[0-9]+$', '8', k),dr)
    solo.walls=cache
    for n,_,_,_,_ in tasks:
        for dr in ['H22','H24']:cache(n,dr)
    with dest.open('x',newline='') as f,ThreadPoolExecutor(6) as pool:
        for i,row in enumerate(pool.map(single,tasks)):
            if not i:w=csv.DictWriter(f,fieldnames=list(row));w.writeheader()
            w.writerow(row);f.flush()
if __name__=='__main__':scout()

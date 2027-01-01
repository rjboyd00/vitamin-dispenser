"""Separate toe length and grade from lip height. Keep the upstream design and pocket unchanged."""
from crosscheck_261230_0204 import *
GRID=list(itertools.product([24.,25.,27.,30.],[0.,.08,.22],[9.,17.]))
def lip(p,base,index):
    c=named(p,base)
    z,t,L=GRID[index]
    c.update(name=f'{base}-L{index:02d}',lip_z=z,toe_grade=t,toe_len=L,parent=base)
    return c
def shape(p,k):
    if '-L' in k:
        a,i=k.split('-L')
        return lip(p,a,int(i))
    return named(p,k)
if __name__=='__main__':
    group=[lip(p,k,i) for p in FRESH for k in ('low','G140') for i in range(len(GRID))]
    experiment('lip',group,[8501],2,Transfer,14)

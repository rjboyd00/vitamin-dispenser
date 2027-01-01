"""Switch only the last two pitches (plus the right-hand clipped end), or only the upstream teeth."""
from combine_261231_1459 import *
from collections import Counter

BOTTLE='reverse_upstream_six'
DRUM='reverse_drum_end'
FOUR=[QUARTER,BOTTLE,DRUM,COMBO[1]]
previous_mesh=rails.reshape

def selective_mesh(name,drum,parts):
    if name not in (BOTTLE,DRUM):
        return previous_mesh(name,drum,parts)
    out=[]
    index=Counter()
    for normal,reverse in zip(shape(QUARTER,drum),shape(COMBO[1],drum),strict=True):
        assert normal['id']==reverse['id'] and normal['move']==reverse['move']
        if normal['role']!='capped_v':
            assert normal==reverse
            out.append(normal)
            continue
        m=normal['move']
        a,b=[np.array(o['vertices']) for o in (normal,reverse)]
        assert np.allclose(a[:,:2],b[:,:2]) and not np.allclose(a[:,2],b[:,2])
        use_reverse=(index[m]<6)==(name==BOTTLE)
        out.append(reverse if use_reverse else normal)
        index[m]+=1
    assert index=={1:8,2:9}
    return out

def prepare():
    for n in (BOTTLE,DRUM):
        add(n,STAGES[QUARTER],base=QUARTER)
        cores[n]=cores[QUARTER]
        settings[n]=settings[QUARTER]
    rails.reshape=selective_mesh
    for n in FOUR:
        assert engine.motion(n)==engine.motion(QUARTER)
        verify(n)
    assert len(set(engine.walls(n,'H24') for n in FOUR))==4
    for a,b,c,d in zip(*(shape(n,'H24') for n in FOUR),strict=True):
        assert (a==b and c==d) or (a==c and b==d)
    assert all(not list((ROOT/'results').glob(k+'_*.csv')) for k in ('sections','refined'))

if __name__=='__main__':
    prepare()
    if not engine.BIN.exists():compile_orbits()
    execute('sections',[BOTTLE,DRUM],MATCHED,workers=12)
    execute('refined',FOUR,MATCHED,workers=12,us=5)

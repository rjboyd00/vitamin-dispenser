"""Additional views of eight-tooth variants. Identical longitudinal launch, zero spin."""
import contacts_261231_1438 as probe
from contacts_261231_1438 import *
N8=[saw(8,x,beta=115) for x in (0,.25,.5,.75)]
if __name__=='__main__':
    if not BINARY.exists():build_probe()
    engine.BIN=BINARY
    probe.scores={(r['design'],r['signature']):r for r in records('isolated')}
    with (HERE/f'pitch8_{stamp()}.npz').open('xb') as f:
        np.savez_compressed(f,**{f'x{i*25}':full_trace(a,ISOLATED[0]) for i,a in enumerate(N8)})
    print([probe.scores[(a,ISOLATED[0]['signature'])]['clean'] for a in N8])

"""Screen only this preselected failure for an illustrative replay. No independent piles."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from feed_261230_1530 import ARCHIVE,run,walls,ThreadPoolExecutor,csv,stamp
if __name__=='__main__':
    pack,=[p for p in ARCHIVE if p['pill']=='BK1' and p['seed']==120606]
    choices=['free55','free15','free35','free75','free90','straddle','polished','air12','open_orbit']
    for name in choices:walls(name,pack['drum'])
    tasks=[(name,pack,'low23',12.5,2) for name in choices]
    path=HERE/f'headroom_{stamp()}.csv'
    with path.open('x',newline='') as f,ThreadPoolExecutor(2) as pool:
        for j,rows in enumerate(pool.map(run,tasks)):
            if not j:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
            w.writerows(rows);f.flush()
            print(choices[j],[(r['status'],r['drops'],r['clean'],r['exited'],r['lead'],round(r['overlip'],1),round(r['yaw'],1)) for r in rows],flush=True)

"""Reproduce two exploratory screens from their original model configurations."""
from pathlib import Path
import json, csv, time
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
import trials_261229_1640 as first
import run_261229_1643 as second

if __name__=='__main__':
    for name,folder,mod in [('guided','guided_261229_1642',first), ('agitation','agitation_261229_1643',second)]:
        source=mod.ROOT/'results'/folder
        config=json.loads(next(source.glob('config*.json')).read_text())
        stamp=datetime.now().strftime('%y%m%d_%H%M')
        dest=source.parent/f'{name}_repeated_{stamp}'
        dest.mkdir()
        (dest/f'config_{stamp}.json').write_text(json.dumps(config,indent=2))
        with ProcessPoolExecutor(max_workers=5) as pool:
            data=[r for cases in pool.map(mod.trial,[(config['configs'],n,config['cycles'],dest,False) for n in config['seeds']]) for r in cases]
        with (dest/f'cycles_{stamp}.csv').open('x',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
        print(dest,len(data),flush=True)

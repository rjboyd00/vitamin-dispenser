"""Generate each film from its own trace. Safely resumable without overwriting earlier versions."""
import time,sys,subprocess,os,json
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SIZES={'replay':6,'screen':384,'springs':192,'control':480,'confirm':480,'finer':96}

def generate(batches,continuous=False):
    renderer=ROOT/'media'/'render_261231_1559.py'
    while True:
        missing=[];done=0
        for group in batches:
            paths=sorted((ROOT/'traces'/group).glob('*.npz'))
            assert len(paths)<=SIZES[group]
            vids={f.name[:-16] for f in (ROOT/'media'/group).glob('*.mp4')}
            for p in paths:
                if p.stem not in vids:missing.append(str(p))
                else:done+=1
        expected=sum(SIZES[g] for g in batches)
        print('Films completed',done,'of',expected,'remaining ready now',len(missing),flush=True)
        if done==expected:return
        if missing:
            jobs=os.environ.get('MOVIE_JOBS','3')
            tag=datetime.now().strftime('%y%m%d_%H%M')
            subprocess.run([sys.executable,str(renderer),*missing,'--jobs',jobs,'--stamp',tag,'--crf','30'],check=True)
        elif continuous:time.sleep(15)
        else:raise SystemExit('Not all traces present yet')

if __name__=='__main__':
    generate([k for k in sys.argv[1:] if k in SIZES] or list(SIZES),'--follow'in sys.argv)

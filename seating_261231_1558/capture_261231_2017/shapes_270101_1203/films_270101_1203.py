"""Use the original film renderer, camera, timebase and palette. Write only here."""
from pathlib import Path
from multiprocessing import get_context
import gzip,json,sys,os
D=Path(__file__).resolve().parent
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[k]='1'
sys.path.insert(0,str(D.parent/'tipping_270101_1132'))
import film_270101_1147 as film
def read(q):
    with gzip.open(D/q['path'].replace('.mp4','.json.gz'),'rt')as f:return json.load(f)
def draw(r):
    film.root=D;film.read=read
    q=dict(path=r['coast_path'],num=81,count=5,chapter='Coast',key=r['shape'],case=r['case'],seed=602,us=125,outcome=r['coast_outcome'],checked=False,trigger=r['coast_trigger'])
    film.clip(q)
if __name__=='__main__':
    rows=json.loads((D/'trials_270101_1203.json').read_text())
    with get_context('spawn').Pool(3)as pool:pool.map(draw,rows,chunksize=1)

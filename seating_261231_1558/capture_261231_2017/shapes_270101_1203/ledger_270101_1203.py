"""Recheck the coast simulation and retain raw per-command data."""
from replay_270101_1203 import *
from threading import local
state=local()
method=type(arm).simulate
def logged(self,*a,**kw):
    result=method(self,*a,**kw)
    state.rows=result[0]
    return result
type(arm).simulate=logged
def run(row):
    a=r.capture(arm,rep,row['case'],ax,brake,ref,us,load)
    with gzip.open(D/row['coast_path'].replace('.mp4','.json.gz'),'rt')as f:assert a==json.load(f)
    return state.rows
if __name__=='__main__':
    rows=json.loads((D/'trials_270101_1203.json').read_text())
    with ThreadPoolExecutor(2)as pool:results=list(pool.map(run,rows))
    with gzip.open(D/'commands_270101_1203.json.gz','wt')as f:json.dump(results,f,default=lambda x:x.tolist(),allow_nan=False)
    for x in results:print(x[0]['tag'],x[0]['drive_ok'],x[0]['confirmed'])

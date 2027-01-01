"""Verify the specific saw reversal shot, then store only the two motion traces needed."""
import sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from profiles_261231_1446 import *
def capture():
    p=next(p for p in SUBSET if p['pill']=='size00' and p['seed']==0)
    data={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for name in ('saw','reverse'):
            a=Saw(2,name,6.).tag
            file=Path(tmp)/'frame_261231_1449.csv'
            result=engine.run((a,p,OFF,25,1),file)[0]
            old=next(r for r in records('shapes') if r['design']==a and r['signature']==p['signature'])
            assert all(str(result[k])==old[k] for k in old)
            data[name]=np.loadtxt(file,delimiter=',')
            print(a,result['clean'],result['seat'],data[name][::20,3].round(1))
    with (HERE/f'flip_{stamp()}.npz').open('xb') as f:np.savez_compressed(f,**data)
if __name__=='__main__':capture()

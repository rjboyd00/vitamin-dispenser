"""Check the saved piles at t=0 only. The imported kernel evaluates one force sample per setup."""
from pathlib import Path
import sys, subprocess, csv, json, hashlib, tempfile
import numpy as np
from scipy.spatial.transform import Rotation
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'source'
HERE = ROOT/'input'
sys.dont_write_bytecode = True
sys.path.insert(0,str(SRC))
from model_261230_1440 import Setting,DATA,text,geometry,stamp
SOURCE=r"""
#include "contacts_261230_1440.hpp"
#include <iomanip>
int main(){
  int n;cin>>n;
  cout << setprecision(17);
  for(int i=0; i<n; ++i) {
    ContactModel rig;rig.read(cin);
    auto reduced=rig;reduced.p.r-=0.15;
    rig.integrate({},0);
    reduced.integrate({},0);
    cout<<rig.initOverlap<<' '<<reduced.initOverlap<<'\n';
  }
}
"""
def configuration(pack):
    c=DATA['configs']['G140-L04'][pack['pill']]
    q=np.array(pack['q'])
    before=np.array(pack['q_before_offset'])
    assert hashlib.sha256(before.tobytes()).hexdigest()==pack['signature']
    before[:,:3]+=c['offset']
    assert np.array_equal(q,before)
    assert pack['drum']==c['drum']
    axes=Rotation.from_quat(q[:,[4,5,6,3]]).as_matrix()[:,:,2]
    law=Setting(zones='12345678',pad_e=.4,pad_mu=.23)
    stream=law.header(c,len(q))
    stream+=''.join(text([*a[:3],*u,0,0,0,0,0,0]) for a,u in zip(q,axes))
    return stream+geometry('G140-L04',pack['drum'])+law.laws()

if __name__=='__main__':
    packs=json.loads((HERE/'holdout_261230_1530.json').read_text())['packs']
    assert len(packs)==72 and len(set((p['seed'],p['pill']) for p in packs))==72
    stream=text([len(packs)])+''.join(map(configuration,packs))
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        exe=Path(d)/'t0'
        subprocess.run(['c++','-std=c++17','-O2','-I',str(SRC),'-x','c++','-','-o',str(exe)],input=SOURCE,text=True,check=True)
        lines=subprocess.check_output([str(exe)],input=stream,text=True).splitlines()
    result=np.array([list(map(float,line.split())) for line in lines])
    assert result.shape==(72,2) and np.isfinite(result).all()
    print('Max full and reduced overlaps in mm',result.max(0),'counts >0',np.sum(result>0,axis=0))
    dest=HERE/f'holdout_overlaps_{stamp()}.csv'
    with dest.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow(['seed','pill','drum','full_max_mm','reduced_max_mm','signature'])
        for p,r in zip(packs,result):w.writerow([p['seed'],p['pill'],p['drum'],*r,p['signature']])
    print(dest)

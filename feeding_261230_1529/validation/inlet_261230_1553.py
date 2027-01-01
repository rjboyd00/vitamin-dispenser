"""Record the signed lead axis and localize wall resistance, leaving the production settings untouched."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from outcomes_261230_1534 import *
import feed_261230_1530 as engine
def probe():
    folder=ROOT/'source'
    cpp=(folder/'drive_261230_1531.cpp').read_text()
    hdr=(folder/'feed_contacts_261230_1531.hpp').read_text()
    def patch(s,old,new):
        assert s.count(old)==1,old
        return s.replace(old,new)
    hdr=patch(hdr,'int contacts=0;','int contacts=0; double backward[130]={};')
    hdr=patch(hdr,'else obs[i].add(kind(id,zone),fn,n,p.dt);','''else {
                obs[i].add(kind(id,zone),fn,n,p.dt);
                if(id<0||id>=130)throw runtime_error("unknown wall");
                obs[i].backward[id]+=max(0.,-n.y)*fn*p.dt*1e-3;
            }''')
    cpp=patch(cpp,'#include "feed_contacts_261230_1531.hpp"','#include "probe.hpp"')
    cpp=patch(cpp,'cout<<",crossings";','cout<<",ux,uy,uz,wall,backward_mNs,crossings";')
    cpp=patch(cpp,'<<initialFeed*1000<<\',\';','''<<initialFeed*1000<<',';
            auto &win=obs[probe];
            auto &ax=leadAxis;
            int w=max_element(win.backward,win.backward+130)-win.backward;
            cout<<ax.x<<','<<ax.y<<','<<ax.z<<','<<w<<','<<win.backward[w]<<',';''')
    cpp=patch(cpp,'string diag(){','V leadAxis; string diag(){')
    cpp=patch(cpp,'auto &o=obs[probe];','auto &o=obs[probe];leadAxis=a.u;')
    p,=[p for p in TEST if p['pill']=='BI1' and p['seed']==155204]
    with TemporaryDirectory() as d:
        d=Path(d)
        (d/'probe.hpp').write_text(hdr)
        (d/'probe.cpp').write_text(cpp)
        engine.BIN=d/'probe'
        subprocess.run(['c++','-std=c++17','-O3',str(d/'probe.cpp'),'-o',str(engine.BIN)],check=True)
        runs=[]
        for design,tag in [('fixed_flush15','fixed'),('vslow15','widths')]:
            rows=run((design,p,'low23',12.5,5))
            prior=[t for t in records(tag) if t['design']==design and t['signature']==p['signature']]
            assert len(rows)==len(prior)==5
            for row,ref in zip(rows,prior):
                assert all(str(row[k])==v for k,v in ref.items())
                assert abs(np.linalg.norm([row[k] for k in ('ux','uy','uz')])-1)<1e-8
                print(*(row[k] for k in 'design turn lead seat exited x y z ux uy uz wall backward_mNs'.split()))
            runs.extend(rows)
    path=ROOT/'validation'/f'inlet_poses_{stamp()}.csv'
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(runs[0]))
        w.writeheader();w.writerows(runs)
    print(path)
if __name__=='__main__':probe()

"""Read-only force and pose probes for the staggered stair. Check every filmed row."""
from compare_261231_1437 import *
import tempfile
from concurrent.futures import ThreadPoolExecutor
HERE=ROOT/'video'
BINARY=ROOT/'build/support_261231_1438'
SOURCE=ROOT/'source'
def build_probe():
    code=(SOURCE/'orbits_261231_1433.cpp').read_text()
    lib=(SOURCE/'feed_contacts_261230_1531.hpp').read_text()
    def inject(s,a,b):
        assert s.count(a)==1
        return s.replace(a,b)
    lib=inject(lib,'struct ContactModel {','struct ContactModel {\n    double J[2][3]={};')
    lib=inject(lib,'V normal=n*fn,f=normal-tang;','''V normal=n*fn,f=normal-tang;
        // Force in g mm/s2, impulses converted to N ms. Only moving teeth are counted.
        if(i==0 && (group==1 || group==2)){
            auto &value=J[group-1];
            value[0]+=max(0.,normal.z)*p.dt*.001;
            value[1]+=f.y*p.dt*.001;
            value[2]+=f.z*p.dt*.001;
        }''')
    code=inject(code,'#include "feed_contacts_261230_1531.hpp"',lib)
    code=inject(code,'round(.005/p.dt)','round(.0005/p.dt)')
    code=inject(code,"        trace<<'\\n';","""        for(auto &r:J)for(double &v:r){trace<<','<<v;v=0;}
        trace<<'\\n';""")
    code=inject(code,'trace<<setprecision(9)','trace<<setprecision(12)')
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra','-I',str(SOURCE),'-x','c++','-','-o',str(BINARY)],input=code,text=True,check=True)

FILM=[WALK,START,saw(5,.5,beta=90),saw(4,.25,beta=115),saw(6,.25,beta=115),saw(8,.5,beta=115),saw(5,0,beta=115),SLIM]
def full_trace(a,p):
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as td:
        f=Path(td)/'trace_261231_1438.csv'
        rows=engine.run((a,p,OFF,12.5,1),f)
        prev=scores[a,p['signature']]
        assert len(rows)==1
        assert all(str(rows[0][k])==v for k,v in prev.items()),a
        ar=np.loadtxt(f,delimiter=',')
        assert ar.shape[1]==22 and np.allclose(np.diff(ar[:,0]),.0005)
        # time,angle,x,y,z,ux,uy,uz,Ly,Lz,Ry,Rz,Vly,Vlz,Vry,Vrz,Lz+,Ly,Lz,Rz+,Ry,Rz
        if a!=SLIM:
            assert np.allclose(ar[:,8:10],-ar[:,10:12]) and np.allclose(ar[:,12:14],-ar[:,14:16])
        return ar[:np.searchsorted(ar[:,0],float(prev['closure_s']))+1]
def summarize(a,p):
    tr=full_trace(a,p)
    t=tr[:,0]
    p0=p['pill']; j=p['seed']
    label=f'{FILM.index(a)}_{p0}_{j}'
    # An impulse-weighted contact burst on each side, in bins of half an orbit.
    # Align each bin with the upward half of that side's path.
    beta=(cases[a].delay-1000)/360
    half=np.floor(2*(18*t-beta+.25)).astype(int)
    intervals=[]
    for h in np.unique(half):
        m=tr[half==h]
        if len(m)<54 or np.min(m[:,3])>-21.675:continue
        left,right=m[:,[16,19]].sum(0)
        own='L' if left>right else 'R'
        if left+right<.01:own='-'
        elif min(left,right)>.4*(left+right):own='both'
        intervals.append(dict(design=a,pill=p0,pose=j,half=int(h),start_ms=round(m[0,0]*1000,2),
            end_ms=round(m[-1,0]*1000,2),y_start=m[0,3],y_end=m[-1,3],mm=m[-1,3]-m[0,3],z_end=m[-1,4],
            left_Nms=left,right_Nms=right,dominant=own,left_y_Nms=m[:,17].sum(),right_y_Nms=m[:,20].sum()))
    return label,tr,intervals
if __name__=='__main__':
    build_probe();engine.BIN=BINARY
    scores={(r['design'],r['signature']):r for r in records('isolated')}
    data={};cells=[]
    for a in FILM:engine.walls(a,'H24')
    with ThreadPoolExecutor(3) as pool:
        for label,tr,rows in pool.map(lambda arg:summarize(*arg),product(FILM,ISOLATED)):
            if label.split('_')[1]=='BI1' or label.endswith('_0'):data[label]=tr
            cells.extend(rows)
    path=HERE/f'contacts_{stamp()}.csv'
    with path.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(cells[0]))
        writer.writeheader();writer.writerows(cells)
    print(len(cells),path)
    with (HERE/f'poses_{stamp()}.npz').open('xb') as f:np.savez_compressed(f,**data)

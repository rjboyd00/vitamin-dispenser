"""Rerun fresh primary fills containing empty turns to distinguish the lead projection from the lowest capsule."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from confirm_261231_0027 import *
from inspect_261231_0018 import empty,group,records
import feed_261230_1530 as engine
def compile_sensor(path):
    s=(ROOT/'source/drive_261230_1531.cpp').read_text()
    def patch(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    patch('string diag(){','''double lowest=999,lowAtClose=999;
    int nearCount=0,throughCount=0,feedContacts=0;string inletData;
    string diag(){
        lowAtClose=999;nearCount=throughCount=feedContacts=0;
        int ix=-1; double tip=-1.e5;
        for(int j=0;j<p.n;j++)if(!b[j].out){
            auto &g=b[j];auto &w=obs[j];
            const double dz=p.h*abs(g.u.z)+p.r;
            lowAtClose=min(lowAtClose,g.x.z-dz);
            const double newtip=g.x.y+abs(g.u.y)*p.h+p.r;
            if(g.x.z<88 && newtip>tip){ix=j;tip=newtip;}
            nearCount+=g.x.z-dz<88;
            throughCount+=g.x.z+dz<88;
            feedContacts+=w.imp[1]>0 || w.imp[2]>0;
        }''')
    patch("double best=-1e5;probe=-1;", """ostringstream extra; extra<<setprecision(9)<<ix;
        if(ix>=0){
            auto& h=b[ix];auto& a=obs[ix];
            extra<<','<<h.x.x<<','<<h.x.y<<','<<h.x.z<<','<<tip-p.lipY<<','<<yaw(h.u)<<','<<pitch(h.u)
                 <<','<<a.ymax-a.ymin<<','<<h.x.y-a.initial.y;
            for(double v:a.resist)extra<<','<<v*1000;
        }else for(int j=0;j<18;j++)extra<<",";
        inletData=extra.str();
        double best=-1e5;probe=-1;""")
    patch('watching=true;',  'lowest=999;watching=true;')
    patch('if(watching){','if(watching){lowest=min(lowest,a.x.z-abs(a.u.z)*p.h-p.r);')
    patch('cout<<",crossings";','cout<<",lowest_dwell_mm,lowest_end_mm,through_plane,fully_below,bank_contacts,ix,cx,cy,cz,dc,angle,tilt,range_y,net_y,base,left,right,toe,roof,throat,rotor,hopper,other,pair,crossings";')
    patch("<<initialFeed*1000<<',';", """<<initialFeed*1000<<','<<lowest<<','<<lowAtClose<<','<<nearCount<<','<<throughCount<<','<<feedContacts<<','<<inletData<<',';""")
    (path/'inspect.cpp').write_text(s)
    engine.BIN=path/'inspect'
    subprocess.run(['c++','-std=c++17','-O3','-I',str(ROOT/'source'),str(path/'inspect.cpp'),'-o',str(engine.BIN)],check=True)
def replay(rows):
    p,=[x for x in CHECK if x['signature']==rows[0]['signature']]
    data=run((PRIMARY,p,OFF,12.5,5))
    assert len(rows)==len(data)
    for t,r in zip(rows,data):
        diff=[k for k in t if str(r[k])!=t[k]]
        assert not diff,(p['signature'],diff)
    return [r for t,r in zip(rows,data) if empty(t)]
def main():
    fills=[r for r in records('confirm') if r['design']==PRIMARY and r['case']==OFF]
    groups=list(group(fills,'signature').values())
    assert len(groups)==48
    misses=[x for x in groups if any(map(empty,x))]
    with tempfile.TemporaryDirectory() as folder:
        compile_sensor(Path(folder))
        with ThreadPoolExecutor(3) as pool:
            rows=[r for ts in pool.map(replay,misses) for r in ts]
    keys='pill seed turn drum lead x y z overlip yaw pitch dy lowest_dwell_mm lowest_end_mm through_plane fully_below bank_contacts ix cx cy cz dc angle tilt range_y net_y base left right toe roof throat rotor hopper other pair contact_throat resist_toe resist_throat'.split()
    dest=ROOT/'check'/f'deck_{stamp()}.csv'
    with dest.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore')
        writer.writeheader();writer.writerows(rows)
    assert len(rows)==sum(map(empty,fills))
    print(dest,len(misses),'piles',len(rows),'misses',sum(t['lowest_dwell_mm']>=88 for t in rows),'no part below neck',sum(t['bank_contacts']>0 for t in rows),'rail or outrigger contact')
if __name__=='__main__':main()

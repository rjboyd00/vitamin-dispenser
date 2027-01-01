"""Read-only instrumentation of the replay solver. Count direct and chained load-bearing contacts across the shelf throat."""
from recover_261231_1431 import *
EXTRA=r"""
    struct ShelfK {
        unsigned both[32]={}, left[32]={}, right[32]={}, contacts[32]={}, cover[32]={};
        unsigned bridge_cover[32]={},bridge_back[32]={},pair_contact[32][32]={},burst_samples=0,burst_one=0, phases=0, one=0, two=0, many=0, unlinked=0;
        double upward[32]={},off[32]={},rear[32]={},hood[32]={},side[32]={};
        unsigned edges[32]={}, L=0,R=0,H=0,B=0;
        int last=-1;
        void add(int it,int i,int j,bool pair,int id,V f){
            if(it!=last){L=R=H=B=0;for(auto &x:edges)x=0;last=it;}
            if(pair){
                edges[i]|=1u<<j; edges[j]|=1u<<i;
            }else if(id==130 || id==131){
                if(id==130)L|=1u<<i;
                else R|=1u<<i;
                upward[i]+=f.z;
            }else if(id==54){rear[i]+=f.z; B|=1u<<i;}
            else if(id>=65 && id<=67){hood[i]+=f.z;if(id==65)H|=1u<<i;}
            else if(id==68 || id==94)side[i]+=f.z;
            else off[i]+=f.z;
        }
        void update(int it,int n,bool pulsing){
            if(it%40)return; // 0.5 ms at 12.5 microseconds
            phases++;burst_samples+=pulsing;
            if(last!=it){unlinked++;return;}
            unsigned neighbors=0;
            for(int i=0;i<n;i++){
                if(L & (1u<<i)){left[i]++;neighbors|=edges[i];}
                if(R & (1u<<i))right[i]++;
                if((L&R)&(1u<<i))both[i]++;
                if(edges[i])contacts[i]++;
                if(H&(1u<<i))cover[i]++;
                if((L&R&H)&(1u<<i))bridge_cover[i]++;
                if((L&R&B)&(1u<<i))bridge_back[i]++;
                if(!(L&R) && (L&(1u<<i)) && (edges[i]&R)){
                    for(int j=0;j<n;j++)if((edges[i]&R)&(1u<<j))pair_contact[i][j]++;
                }
            }
            if(L&R){one++; burst_one+=pulsing;return;}
            if(neighbors&R){two++;return;}
            unsigned reached=L|neighbors;
            for(int k=0;k<n;k++){
                unsigned prev=reached;
                for(int i=0;i<n;i++)if(reached&(1u<<i))reached|=edges[i];
                if(prev==reached || (reached&R))break;
            }
            if(reached&R)many++;else unlinked++;
        }
    } shelfK;
"""
OUTPUT=r"""
    void exportK(int cmd){
        auto &g=shelfK;
        for(int i=0;i<p.n;i++){
            auto &a=b[i];
            trace<<cmd<<','<<i<<','<<bursts<<','<<it*p.dt<<','<<a.out<<','<<a.x.x<<','<<a.x.y<<','<<a.x.z<<','<<a.u.x<<','<<a.u.y<<','<<a.u.z
                 <<','<<g.phases<<','<<g.one<<','<<g.two<<','<<g.many<<','<<g.unlinked<<','<<g.left[i]<<','<<g.right[i]<<','<<g.both[i];
            for(double z:{g.upward[i],g.hood[i],g.rear[i],g.side[i],g.off[i]})trace<<','<<z*p.dt*.001;
            trace<<','<<g.cover[i]<<','<<g.bridge_cover[i]<<','<<g.bridge_back[i]<<','<<g.burst_samples<<','<<g.burst_one;
            for(int j=0;j<16;j++)trace<<','<<g.pair_contact[i][j];
            trace<<'\n';
        }
        shelfK=ShelfK{};
    }
"""
def insert(s,a,b):
    assert s.count(a)==1
    return s.replace(a,b)
def compile_sensor(root):
    engine.BIN=root/'support_261231_1434'
    s=(study/'source'/'feed_contacts_261230_1531.hpp').read_text()
    s=insert(s,'struct ContactModel {','struct ContactModel {'+EXTRA)
    s=insert(s,'V roll=tangent(a.omega-w,n);','if(watching)shelfK.add(it,i,j,pair,id,f);V roll=tangent(a.omega-w,n);')
    (root/'feed_contacts_261230_1531.hpp').write_text(s)
    c=(study/'source'/'validation_261231_1232.cpp').read_text()
    c=insert(c,'void record(){',OUTPUT+'\n    void record(){return;')
    c=insert(c,'        measure();','        if(watching)shelfK.update(it,p.n,it*p.dt-startBurst<2/freq);\n        measure();')
    c=insert(c,'watching=false;','watching=false;exportK(k+1);')
    c=insert(c,'rig.trace<<setprecision(9);','rig.trace<<setprecision(12);')
    src=root/'support_261231_1434.cpp'
    src.write_text(c)
    subprocess.run(['c++','-std=c++17','-O3','-I',str(study/'source'),str(src),'-o',str(engine.BIN)],check=True)
def sensor(p):
    with tempfile.TemporaryDirectory(dir=here) as td:
        f=Path(td)/'support_261231_1434.csv'
        new=run((SLIM,p,OFF,12.5,8),f)
        old=by[p['signature']]
        for t,g in zip(new,old):
            assert set(g)==set(t) and all(g[k]==str(t[k]) for k in g)
        assert len(new)==len(old)==8
        raw=list(csv.reader(f.open()))
        print('contact match',p['pill'],p['seed'],len(raw),flush=True)
        assert len(raw)==128
        return [[p['pill'],p['seed']]+r for r in raw]
fields='pill seed turn id bursts_to_close t out x y z ux uy uz samples direct chain2 chain3plus none left right both wing_jz hood_jz rear_jz side_jz other_jz cover bridge_cover bridge_back pulse_samples pulse_direct'.split()+[f'pair_{j}' for j in range(16)]
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=here) as td:
        compile_sensor(Path(td))
        with ThreadPoolExecutor(3) as pool:items=[r for result in pool.map(sensor,work) for r in result]
    assert all(len(t)==len(fields) for t in items)
    with (here/'support_261231_1434.csv').open('x',newline='') as fp:
        w=csv.writer(fp);w.writerow(fields);w.writerows(items)

"""Same saved poses against solver resolution, nominal surface, and seam sensitivity."""
from feed_261230_1530 import *
import feed_261230_1530 as solver
SUB=TEST[:24]
NAMES=['reference','compact','locked','mm28','mm60']
def alternate():
    hdr=(ROOT/'source/feed_contacts_261230_1531.hpp').read_text()
    a='            V cr=y.local(a.x),hr=y.local(h);'
    b='                        force(i,p.n+(g.group'
    assert hdr.count(a)==hdr.count(b)==1
    hdr=hdr.replace(a,a+'''
            Hit kept[64];int owners[64];int nKept=0;
    ''').replace(b,'''                        if(q.overlap<=1e-13)continue;
                        int owner=g.group?1+g.group:rot;
                        // Coincident normals and contact points on one rigid body.
                        bool duplicate=false;
                        for(int jj=0;jj<nKept;jj++)
                            if(owners[jj]==owner && sq(kept[jj].p-q.p)<1e-8 && sq(kept[jj].n-q.n)<1e-8){duplicate=true;break;}
                        if(duplicate)continue;
                        if(nKept==64)throw runtime_error("contact overflow");
                        owners[nKept]=owner;kept[nKept++]=q;
'''+b)
    folder=ROOT/'build'
    folder.mkdir(exist_ok=True)
    (folder/'seam_261230_1540.hpp').write_text(hdr)
    (folder/'dedup_261230_1540.cpp').write_text((ROOT/'source/drive_261230_1531.cpp').read_text().replace('feed_contacts_261230_1531.hpp','seam_261230_1540.hpp'))
    target=folder/'unique_261230_1540'
    subprocess.run(['c++','-std=c++17','-O3',str(folder/'dedup_261230_1540.cpp'),'-o',str(target)],check=True)
    return target
if __name__=='__main__':
    solver.BIN=alternate()
    batch('unique',jobs(NAMES,SUB,us=12.5,n=5),workers=6)
    solver.BIN=BIN
    batch('refine',[ (d,p,'low23',u,5) for u in (25,5) for p in SUB for d in NAMES ],workers=9)

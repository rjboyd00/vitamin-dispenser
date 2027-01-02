"""Follow a common single to an instrumented catch. Heights are measured from the old shaft."""
from compare_270101_1605 import *
def build():
    src=(CELL/'drive_270101_1604.cpp').read_text()
    def patch(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    patch('int mask=shadow(-32.+cfg[50]);','int mask=shadow(cfg[51]+cfg[50]);')
    patch('p[2]<-32 && !crossed[i]','p[2]<cfg[51] && !crossed[i]')
    patch('double load=max(0.,force[0]*1.e-6);','''double load=max(0.,force[0]*1.e-6);
                for(int h:{0,1}){
                    int id=pair.geom[h],p=m->geom_bodyid[pair.geom[1-h]]-(m->nbody-n);
                    if(p<0||id<int(cfg[52])||id>=int(cfg[52])+5||load<=0.)continue;
                    const double*vel=d->efc_vel+pair.efc_address;
                    meter[18]=max(meter[18],load);
                    meter[19]+=load;
                    meter[20]+=load*dt;
                    meter[21]=max(meter[21],-pair.dist);
                    meter[22]=max(meter[22],-vel[0]);
                    if(!meter[24]){meter[23]=since;meter[24]=p+1;}
                    meter[25]+=load*max(0.,-vel[0])*dt;
                    if(id>int(cfg[52]))meter[26]=max(meter[26],load);
                }''')
    patch('        if(limit){\n            // Project','''        meter[27]=max(meter[27],meter[19]);meter[19]=0.;
        if(meter[24]>0){
            int p=int(meter[24])-1;
            double vy=d->qvel[m->nv-6*(n-p)+2];
            meter[28]=max(meter[28],vy);
            meter[29]=d->qpos[m->nq-7*(n-p)+2];
        }
        if(limit){
            // Project''')
    path=CELL/'tray_270101_1608.cpp'
    if not path.exists():
        with path.open('x') as f:f.write(src)
    assert path.read_text()==src
    f=engine(path);f.argtypes=observe.argtypes
    return f
caught=build()
@dataclass(frozen=True)
class Receiver:
    name:str
    base:Option
    plane:float
    soft:bool
modes=[Receiver(prefix+('Pad'if soft else 'Rigid'),o,z,soft)
       for prefix,o,z in [('drum',options[0],-32.),('deep',options[3],-32.),('near',options[3],5.)]
       for soft in (False,True)]
class Tray(Paired):
    def __init__(self,job,receiver,off=583000000):
        self.receiver=receiver
        super().__init__(job,receiver.base,off)
        s=self.s;d=receiver.plane-18.0
        # 26 x 23.75 mm interior, 5 mm internal rim height. Clear of cap at Y=-12.375.
        parts=[slab((-14.5,14.5),(-12.,14.75),(d-2,d))]
        for x in [(-14.5,-13),(13,14.5)]:parts.append(slab(x,(-12.,14.75),(d,d+5)))
        for y in [(-12.,-10.5),(13.25,14.75)]:parts.append(slab((-13,13),y,(d,d+5)))
        xml=s.xml.replace('</worldbody>',''.join(parts)+'</worldbody>')
        old=s.model
        m=mj.MjModel.from_xml_string(xml)
        first=int(sum(old.geom_bodyid==0))
        assert m.ngeom==old.ngeom+5 and np.array_equal(np.delete(m.geom_dataid,np.s_[first:first+5]),old.geom_dataid)
        assert np.all(m.geom_bodyid[first:first+5]==0)
        self.first=first
        self.zone=np.insert(self.zone,first,np.ones(5,np.int32))
        s.model=m;s.data=mj.MjData(m)
        if receiver.soft:m.geom_solref[first:first+5]=[.00125,.395]
    def settings(self,c):
        return super().settings(c)+[self.receiver.plane,self.first]
    def solver(self,*args):
        return caught(*args,self.zone.ctypes.data,self.data.ctypes.data)
    def log(self):
        row=evaluate(self)
        o=self.data[156:]
        row.update(receiver=self.receiver.name,plane=self.receiver.plane,landing_N=o[18],landing_Ns=o[20],
            landing_depth=o[21],contact_speed=o[22],land_s=o[23],landed=int(o[24]),landing_work_mJ=o[25],
            rim_N=o[26],combined_N=o[27],up_mm_s=o[28],last_z=o[29])
        return row
def impact(job):
    out=[Tray(job,r).log()for r in modes]
    assert len({r['launch']for r in out})==len({r['signals']for r in out})==1
    return out
def common(source):
    block=defaultdict(dict)
    for t in read_data(source,'screen'):
        block[int(t['case']),t['load']][t['arm']]=t
    assert len(block)==267
    return [(*k,0,62.5,1)for k,v in block.items()if all(v[tag]['one']=='True'for tag in ('moving','slide135'))]
if __name__=='__main__':
    if 'test'in sys.argv:
        for r in impact((12541,'solo',0,62.5,1)):
            print(r['receiver'],r['code'],r['one'],r['pulse'],r['landed'],*[round(r[k],4) for k in ('landing_N','combined_N','landing_depth','contact_speed','exit_speed','last_z')])
    else:
        # The prerelease study used side wall strips 0.50 mm shorter. Verify identical selection on the corrected screen.
        src=CELL if (CELL/'screen_270101_1605.csv.gz').is_file() else CELL/'drafts/wall'
        jobs=common(src)
        assert len(jobs)==91
        run_batch(jobs,CELL/'catch_270101_1608.csv.gz',impact,4)


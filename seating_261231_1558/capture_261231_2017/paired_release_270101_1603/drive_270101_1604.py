"""Force-limited floor and shared outlet observer for the alternate gate trial."""
from cell_270101_1603 import *
def compile_pair():
    src=(CELL.parent/'speed_270101_1540'/'rate_270101_1542.cpp').read_text()
    def edit(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    edit('    Exposure observer(table,zone);','''    Exposure observer(table,zone);
    double *meter=table+156;
    const double opening=cfg[47],cap=cfg[48]*1e6,travel=16.355;
    const bool slide=opening>0.;
    bool fault=false,back=false,lit=false;
    int pulses=0,dark=0,empty=0;
    double backAt=0,stuck=0;
    double across[3]={1,0,0};
''')
    edit('    double measured[512]={};','''    auto shadow=[&](double z){
        int mask=0;
        for(int p=0;p<n;p++){
            int gid=links[p];
            const double *a=d->geom_xpos+3*gid;
            double radius=m->geom_rbound[gid];
            if(abs(a[2]-z)>radius+.05)continue;
            for(int y=0;y<9;y++){
                double origin[3]={-28.,3.5*(y-4)+cfg[49],z};
                if(abs(a[1]-origin[1])>radius+.05)continue;
                double dist=mj_rayMesh(m,d,gid,origin,across,nullptr);
                if(dist>=0&&dist<56.)mask|=1<<y;
            }
        }
        return mask;
    };
    double measured[512]={};''')
    edit('        if(ids[8]>=0){','''        const double since=turn<0?-10.:t-.01*turn;
        if(slide){
            int j=ids[8],i=m->jnt_qposadr[j],v=m->jnt_dofadr[j];
            double &pos=d->qpos[i],&speed=d->qvel[v];
            // Closed mechanical stop and finite travel of the linear rail.
            if((pos<=0&&speed<0)||(pos>=travel&&speed>0))speed=0.;
            pos=clamp(pos,0.,travel);
            if(turn>=0 && !back && !cut && since>=.38 && since<=.55 &&
               pulses==1 && !fault && empty>=40 && pos>=travel-.12){
                back=true;backAt=t;meter[0]=since;
            }
            double span=back?.135:opening;
            double u=clamp((back?t-backAt:since)/span,0.,1.);
            double target=travel*(back?1.-step01(u):step01(u));
            double rate=(back?-1.:1.)*.5*PI*travel/span*sin(PI*u);
            double error=target-pos;
            const double acceleration=(u>0. && u<1.)?(back?-1.:1.)*.5*PI*PI*travel/(span*span)*cos(PI*u):0.;
            double request=6.*acceleration+28000.*error+650.*(rate-speed);
            double force=clamp(request,-cap,cap);
            if(turn>=0){
                stuck=abs(error)>1.0?stuck+dt:0;
                if(stuck>.012&&!cut){cut=true;report[75]=t*100;report[76]=pos;}
                meter[1]=max(meter[1],pos);meter[2]=max(meter[2],abs(error));
                meter[3]=max(meter[3],abs(speed));
                meter[4]=max(meter[4],abs(force)*1e-6);
                if(!cut && abs(request)>cap)meter[5]+=dt;
            }
            d->qfrc_applied[v]=cut?clamp(-650.*speed,-cap,cap):force;
        }else if(ids[8]>=0){''')
    edit('                if(cut)frac=1.;else if(turn>=0)', '''                if(cut||(slide&&turn>=0&&(!back||d->qpos[4]>.12||fault)))frac=1.;else if(turn>=0)''')
    edit('        observer.track(m,d,n,t);','''        observer.track(m,d,n,t);
        // Sensor geometry at time k. Evaluate at 2 kHz. An invalid waveform or absent
        // confirmation inhibits the slide reset. These signals are independent of exit truth.
        if(k%(tick/20)==0){
            int mask=shadow(-32.+cfg[50]);
            int sample=k/(tick/20);
            if(sample>=0&&sample<9200)meter[32+sample]=mask;
            if(mask){
                if(!lit){pulses++;if(pulses==1)meter[6]=since;}
                if(turn<0||since<.040||since>1.0||pulses>1||(mask&(mask+(mask&-mask))))fault=true;
                dark++;empty=0;
                if(dark>=39)fault=true;
            }else if(lit||pulses)empty++;
            lit=mask!=0;
            meter[7]=pulses;meter[8]=dark;meter[9]=empty;meter[10]=fault;
        }
        if(turn>=0){
            for(int c=0;c<d->ncon;c++){
                auto& pair=d->contact[c];if(pair.efc_address<0)continue;
                double force[6];mj_contactForce(m,d,c,force);
                double load=max(0.,force[0]*1.e-6);
                if(load>meter[11]){meter[11]=load;meter[12]=since;
                    meter[13]=zone[pair.geom[0]]+zone[pair.geom[1]];}
                meter[14]+=load*dt;
                meter[15]=max(meter[15],-pair.dist);
                const double *v=d->efc_vel+pair.efc_address;
                meter[16]+=max(0.,-force[1]*v[1]-force[2]*v[2])*1e-6*dt;
                if(back)meter[17]=max(meter[17],load);
            }
        }''')
    dest=CELL/'drive_270101_1604.cpp'
    if not dest.exists():
        with dest.open('x')as f:f.write(src)
    assert dest.read_text()==src
    func=engine(dest);func.argtypes=observe.argtypes
    return func
drive=compile_pair()
@dataclass(frozen=True)
class Option:
    name:str
    profile:Jaw
    ms:int=0
    cap:float=.12
options=[Option('moving',immediate),Option('park',park75),Option('slide90',slide,90),Option('slide135',slide,135)]
class Paired(Motion):
    def __init__(self,job,option,off=583000000):
        s,opt=rig_for(job,option.profile)
        Shift.__init__(self,s,*job,off,opt,profile=option.profile)
        self.zone=labels(s)if option.ms else assign(s)
        self.data=np.zeros(156+32+9200,dtype=float)
        self.option=option
        rng=np.random.default_rng(self.key+6213)
        self.align=rng.normal(0,.08,2)*job[4]
    def settings(self,c):
        cfg=super().settings(c)
        assert len(cfg)==44 and cfg[5]==0
        return cfg+[4.2,4.2,0,self.option.ms*.001,self.option.cap,*self.align]
    def solver(self,*args):
        return drive(*args,self.zone.ctypes.data,self.data.ctypes.data)
if __name__=='__main__':
    for o in options:
        q=Paired((12541,'solo',0,62.5,1),o)
        print(o.name,q.motion(q.opt.control()),q.arrays[-1][:10],q.arrays[-1][23:26],q.data[156:174])


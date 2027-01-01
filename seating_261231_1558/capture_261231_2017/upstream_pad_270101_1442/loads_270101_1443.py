"""Instrument the shared upstream mechanism in place. No downstream success claim."""
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parent
LAND=OUT.parent/'landing_270101_1307'
sys.path.insert(0,str(LAND))
from permit_270101_1319 import *
from spacer_270101_1212 import orientation
import hashlib
from collections import Counter
def build():
    code=(LAND/'permit_270101_1319.cpp').read_text()
    def edit(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    # Log individual point peaks, summed per-tablet normal loads, compression work, and normal impulses.
    edit('int pinch=0;','''int pinch=0;
        double sumF[10][12]={};
        auto accumulate=[&](int zone,const mjContact& c,int a,int b,double N,double approach){
            double* row=report+1120+16*zone;
            if(N>row[0]){row[0]=N;row[1]=t;row[2]=c.geom[0];row[3]=c.geom[1];mju_copy3(row+4,c.pos);}
            row[7]=max(row[7],-c.dist);
            row[8]=max(row[8],approach);
            row[9]+=N*dt*1000.;       // mN s, sum positive normal impulses
            row[10]+=N*approach*dt;    // mJ, compressive work only
            if(a>=0)sumF[zone][a]+=N;
            if(b>=0)sumF[zone][b]+=N;
        };''')
    edit('auto&c=d->contact[j];','''auto&c=d->contact[j];
            int g0=c.geom[0],g1=c.geom[1];
            int a=m->geom_bodyid[g0]-(m->nbody-n),b=m->geom_bodyid[g1]-(m->nbody-n);
            int g=a<0?g0:g1;
            bool pair=a>=0 && b>=0, stair=!pair && g>=116 && g<=140;
            bool wing=!pair && g>=114 && g<=115;
            if(!(a>=0 || b>=0) || !(wing || stair || c.pos[1]<-21.675))continue;
            if(c.efc_address>=0){
                double wrench[6];mj_contactForce(m,d,j,wrench);
                double N=max(0.,wrench[0])*1.e-6;
                if(N>0){
                    double approach=max(0.,-d->efc_vel[c.efc_address]);
                    accumulate(0,c,a,b,N,approach);
                    accumulate(t>=.20?7:9,c,a,b,N,approach);
                    accumulate(stair?2:wing?3:pair?4:g==113?5:6,c,a,b,N,approach);
                    if(stair||wing){
                        accumulate(1,c,a,b,N,approach);
                        if(t>=.20)accumulate(8,c,a,b,N,approach);
                    }
                }
            }''')
    edit('const double *p=d->qpos+nq-7*(n-i);','''for(int zone=0;zone<10;zone++){
                double* row=report+1120+zone*16;
                if(sumF[zone][i]>row[11]){row[11]=sumF[zone][i];row[12]=t;row[13]=i;}
                if(sumF[zone][i]>=.5)row[14]+=dt*1000;
                if(sumF[zone][i]>0)row[15]+=dt*1000;
            }
            const double *p=d->qpos+nq-7*(n-i);
            if(p[1]>=-28 && p[2]>=13 && p[2]<=43.5 && report[1300+i]==0)
                report[1300+i]=t+dt;''')
    edit('stats[7+2*n]=dwell[i]*m->opt.timestep;','''stats[7+2*n]=dwell[i]*m->opt.timestep;
                report[1320]=t;report[1321]=i;mju_copy3(report+1322,p);''')
    src=OUT/'monitor_270101_1443.cpp'
    if not src.exists():src.write_text(code)
    assert src.read_text()==code
    return engine(src)
monitor=build()
G=[2074,9013,3347,473,27,3661]
# Keep target stiffness approximately constant for damping-only change (tau * ratio fixed).
# For a softer surface increase the time constant by sqrt(2) at the new damping ratio.
DAMP=.000670
SOFT=DAMP*math.sqrt(2)
ARMS={'reference':('both',.001,.335,.23),'damped':('both',DAMP,.50,.23),
      'soft_both':('both',SOFT,.50,.23),'grippy':('both',SOFT,.50,.60),
      'soft_wings':('wings',SOFT,.50,.23),'soft_stairs':('stairs',SOFT,.50,.23),
      'soft_only':('both',.001*math.sqrt(2),.335,.23)}
ZONES='up pad stair wing pair web other active activepad filling'.split()
FIELDS='point_N peak_s geom_a geom_b peak_x peak_y peak_z depth_mm approach_mm_s impulse_mNs compression_mJ sum_N sum_s sum_body halfN_ms contact_ms'.split()
def prepare(tr,arm):
    m=tr.s.model
    assert tr.s.design.hopper=='wing' and tr.s.design.stair=='stock'
    assert m.ngeom==155+tr.s.n and np.allclose(m.geom(113).pos[1],-52.2,atol=.2)
    for g in (114,115):
        b=m.body(m.geom_bodyid[g]);assert b.jntadr[0]<0 and np.allclose(b.pos,[0,-56.6,45])
    for g in range(116,141):assert m.joint(m.body_jntadr[m.geom_bodyid[g]]).name in ('ly','ry')
    z,tau,ratio,mu=ARMS[arm]
    idx=np.r_[114:141] if z=='both' else np.r_[114:116] if z=='wings' else np.r_[116:141]
    assert np.allclose(m.geom_solref[idx],[.001,.335]) and np.all(m.geom_priority[idx]==1)
    m.geom_solref[idx]=[tau,ratio];m.geom_friction[idx,0]=mu
def simulate(tr,source=monitor):
    s=tr.s;m=s.model;d=s.data
    mj.mj_resetData(m,d)
    d.qpos[-7*s.n:]=tr.start.ravel()
    cfg=np.array(tr.settings(tr.opt.control()),float)
    steps=round(1./s.dt);stride=round(.002/s.dt)
    assert steps%stride==0 and len(cfg)==37
    x=np.empty((steps//stride+1,m.nq));st=np.zeros(10+2*s.n)
    ev=np.zeros((512,10));a=np.zeros(1340)
    signals=[x,st,cfg,tr.errors,ev,a]
    result=source(m._address,d._address,s.n,steps,stride,*tr.base.drive(),*[v.ctypes.data for v in signals])
    x=x[:int(st[-1])]
    assert result<0 or (len(x)==result==501 and a[3]<0)
    assert np.array_equal(x[0,-s.n*7:],tr.start.ravel())
    return min(0,result),x,st,a
def run_one(job):
    i,load,r,us,arm,offset=job
    tr=make_trial((i,load,r,us,1),guarded,{i:Long},offset,Local)
    s=tr.s;prepare(tr,arm)
    code,x,st,a=simulate(tr)
    if r==0 and arm=='reference':
        old=simulate(tr,tr.solver)
        assert np.array_equal(x,old[1]) and old[0]==code
    v=tr.s.vs[0];p=x[:,-7*s.n:].reshape(len(x),s.n,7)
    crossed=a[1300:1300+s.n];reached=crossed>0
    ids=np.flatnonzero(reached)
    near=(p[:,:,2]<=43.5)&(p[:,:,2]>13)
    first=np.where(near.any(axis=1))[0];arrival='';leader='';angle=''
    if len(ids):
        leader=int(ids[np.argmin(crossed[ids])]);arrival=crossed[leader]
        k=min(len(p)-1,round(arrival/.002));angle=orientation(s.cases[leader],rotation(p[k,leader,3:]))
    clear=[]
    for j in range(s.n):
        for k in np.flatnonzero(near[:,j]):
            if (v@rotation(p[k,j,3:])[2]).max()+p[k,j,2]<43.5:clear.append(k*.002);break
    t=tr.meta;dims=np.ptp(v,axis=0)
    out=dict(case=i,shape=t['shape'],family='softgel' if t['shape']=='softgel' else 'tablet',
        length=dims[2],width=dims[0],thickness=dims[1],mass_g=s.cases[0]['mass_g'],
        load=load,rep=r,seed=tr.key,pose=t['pose'],us=us,arm=arm,offset=offset,solver=code,record_s=(len(p)-1)*.002,
        first_neck_s=min(clear) if clear else '',neck_count=len(clear),first_arrival_s=arrival,leader=leader,angle_deg=angle,
        arrived=bool(len(ids)),arrival_count=len(ids),aligned=bool(len(ids)and angle<=12),furthest_y=p[:,:,1].max(),
        motion_revs=a[20],saturated_ms=a[12]*1000,brake_s=a[7] if a[7]<1 else '',
        pinch_ms=st[-3]*1000,pinch_zone=int(st[-2]),pinch_end_s=a[1320],pinch_id=int(a[1321]),
        pinch_x=a[1322],pinch_y=a[1323],pinch_z=a[1324],peak_mm=st[0],
        digest=hashlib.sha256(x.tobytes()).hexdigest()[:16],max_speed=st[6])
    for j,z in enumerate(ZONES):
        for key,val in zip(FIELDS,a[1120+16*j:1136+16*j]):
            out[z+'_'+key]=round(val,9)
    assert np.isclose(out['up_compression_mJ'],sum(out[x+'_compression_mJ']for x in ('stair','wing','pair','web','other')),atol=1.e-7)
    return out
def batch_write(jobs,name):
    with ThreadPoolExecutor(2)as pool,open(OUT/name,'x')as f:
        writer=None
        for j,row in enumerate(pool.map(run_one,jobs)):
            if not writer:writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
            writer.writerow(row);f.flush()
            if j%14==0:print(j,len(jobs),row['case'],row['solver'],row['up_sum_N'],row['arrived'],flush=True)
if __name__=='__main__':
    jobs=[(i,l,r,62.5,k,271000000)for r in range(6)for i in G for l in (['solo','pile'] if r<3 else ['pile']) for k in ARMS]
    batch_write(jobs,'pairs_270101_1443.csv')

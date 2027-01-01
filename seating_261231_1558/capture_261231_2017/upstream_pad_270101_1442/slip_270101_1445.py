"""Repeat and independently verify the contact screen with tangential-force telemetry."""
import loads_270101_1443 as sim
from loads_270101_1443 import *
from threading import local
note=local()
def instrument():
    code=(OUT/'monitor_270101_1443.cpp').read_text()
    before='row[9]+=N*dt*1000.;'
    assert code.count(before)==1
    add='''
            double* slip=report+1340+10*zone;
            int c0=c.efc_address;
            double tx=d->efc_force[c0+1]*1.e-6, ty=d->efc_force[c0+2]*1.e-6;
            double vx=d->efc_vel[c0+1],vy=d->efc_vel[c0+2];
            double T=hypot(tx,ty);
            slip[0]=max(slip[0],T);
            slip[1]+=T*dt*1000;
            slip[2]+=max(0.,-(tx*vx+ty*vy))*dt;
            slip[3]=max(slip[3],hypot(vx,vy));
            if(N>=row[0]){slip[4]=approach;slip[5]=T;}
            if(slip[6]==0)slip[6]=t;
            slip[7]=max(slip[7],T/N);
            slip[8]+=max(0.,tx*vx+ty*vy)*dt;
            slip[9]=max(slip[9],fabs(N-d->efc_force[c0]*1.e-6));
    '''
    src=OUT/'slip_270101_1445.cpp'
    new=code.replace(before,add+before)
    if not src.exists():src.write_text(new)
    assert src.read_text()==new
    lib1=engine(src)
    def wrapper(*args):
        a=np.zeros(1440)
        result=lib1(*args[:-1],a.ctypes.data)
        ct.memmove(args[-1],a.ctypes.data,1340*8)
        note.data=a[1340:].reshape(10,10)
        return result
    return wrapper
sim.simulate.__defaults__=(instrument(),)
names='shear_N shear_mNs slip_mJ tangent_mm_s closing_at_peak_mm_s shear_at_peak_N first_s peak_ratio reverse_work_mJ wrench_delta'.split()
def enrich(job):
    row=run_one(job)
    assert note.data[:,9].max()<1.e-9
    for zone,values in zip(ZONES,note.data):
        for k,v in zip(names,values):row[zone+'_'+k]=round(v,9)
    assert np.isclose(row['up_slip_mJ'],sum(row[x+'_slip_mJ']for x in ('stair','wing','pair','web','other')),atol=1.e-7)
    return row
def execute(cases,name):
    with ThreadPoolExecutor(2)as pool,open(OUT/name,'x')as out:
        writer=None
        for j,row in enumerate(pool.map(enrich,cases)):
            if not writer:writer=csv.DictWriter(out,fieldnames=list(row));writer.writeheader()
            if row['us']==62.5 and row['offset']==271000000:
                ref=raw[(row['seed'],row['arm'])]
                for k in ('digest','solver','up_sum_N','up_compression_mJ','arrived','pose','pinch_ms'):
                    assert str(row[k])==ref[k],(j,k,row[k],ref[k])
            writer.writerow(row);out.flush()
            if j%50==0:print(name,j,len(cases),row['solver'],flush=True)
if __name__=='__main__':
    raw={(int(r['seed']),r['arm']):r for r in csv.DictReader(open(OUT/'pairs_270101_1443.csv'))}
    assert len(raw)==378
    full=[(int(r['case']),r['load'],int(r['rep']),62.5,r['arm'],271000000)for r in raw.values()]
    execute(full,'enriched_270101_1445.csv')
    finer=[(i,l,r,31.25,k,o)for i,l,r,us,k,o in full if r<2]
    execute(finer,'finer_270101_1445.csv')
    challenge=[(3347,'pile',r,us,k,90000000) for r in [0,1] for us in [62.5,31.25] for k in ARMS]
    execute(challenge,'challenge_270101_1445.csv')

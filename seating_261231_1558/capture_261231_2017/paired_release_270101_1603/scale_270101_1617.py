"""Retrospective virtual balance. Integrate actual vertical tray reaction on archived exits."""
from tray_270101_1608 import *
from readout_270101_1613 import read,key,val
def compile_scale():
    src=(CELL/'tray_270101_1608.cpp').read_text()
    key='meter[20]+=load*dt;'
    assert src.count(key)==1
    src=src.replace(key,key+'''
                    double *weight=table+156+32+9200;
                    weight[10+p]=1;
                    // MuJoCo contact frame axes are rows. The constraint acts on geom2.
                    if(k>=(turn+100)*tick && k<(turn+106)*tick){
                        const double vertical=force[0]*pair.frame[2]+force[1]*pair.frame[5]+force[2]*pair.frame[8];
                        weight[k/tick-turn-100]+=(h==0?1.:-1.)*vertical/9810./tick;
                    }''')
    path=CELL/'scale_270101_1617.cpp'
    if not path.exists():
        with path.open('x')as f:f.write(src)
    assert path.read_text()==src
    func=engine(path);func.argtypes=observe.argtypes
    return func
balance=compile_scale()
class Scale(Tray):
    def solver(self,*args):
        self.data=np.zeros(156+32+9200+24)
        return balance(*args,self.zone.ctypes.data,self.data.ctypes.data)
    def weigh(self):
        r=self.log()
        a=self.data[-24:]
        spec=1000*self.s.model.body_mass[-1]
        samples=a[:6]*1000
        assert np.isfinite(samples).all() and np.all(samples>=-1.)
        n=self.s.n
        ends=self.arrays[0][-1,-7*n:].reshape(n,7)[:,:3]
        below=ends[ends[:,2]<-65]
        center=ends[(ends[:,2]<-32)&(np.abs(ends[:,0])<14.5)&(ends[:,1]>=-12)&(ends[:,1]<=14.75)&(ends[:,2]>=-51)]
        return dict(**r,below=len(below),centers=len(center),
                    position='|'.join(','.join(str(round(z,5))for z in p)for p in ends),unit_mg=spec,net_mg=samples.mean(),span_mg=np.ptp(samples),
                    ratio=samples.mean()/spec,contact_count=int(sum(a[10:10+n])),
                    readings='|'.join(str(round(x,5))for x in samples))
def select():
    # Every multiple, plus one cleanly signalled thin control per eligible shape and arm.
    jobs=[(r,645300000)for r in read('risk')if int(r['holes'])>1]
    chosen=set()
    for r in read('screen'):
        choice=(r['arm'],r['shape'])
        if val(r,'interlock') and val(r,'one') and choice not in chosen:
            jobs.append((r,583000000));chosen.add(choice)
    assert len(jobs)==97+len(chosen)
    return jobs
def rerun(job):
    r,offset=job
    opt,=[o for o in options if o.name==r['arm']]
    row=Scale((*key(r),1),Receiver('matchedPad',opt,-32.,True),off=offset).weigh()
    assert row['launch']==r['launch'] and row['signals']==r['signals']
    row.update(archived_multiple=int(r['holes'])>1,archived_n=int(r['holes']),archived_permit=val(r,'interlock'),
               original_pre=r['pre'],pre_match=row['pre']==r['pre'])
    return [row]
if __name__=='__main__':
    jobs=select()
    run_batch(jobs,CELL/'weighed_270101_1617.csv.gz',rerun,4)


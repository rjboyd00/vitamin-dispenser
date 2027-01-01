"""Small mechanism checks with known initial orientation. These are not random fills."""
from testbench_261229_1644 import *
def checks():
    summaries=[]
    for name,coords,axis,length,expected in [
        ('aligned',[[0,0,17.4]],[[1,1,0,0]],23.4,('complete',1)),
        ('end_first',[[0,0,24.8]],[[1.,0,0,0]],23.4,('stall',0)),
        ('pair',[[0,-5.7,17.5],[0,5.7,17.5]],[[1,1,0,0]]*2,11.0,('complete',2))]:
        q=np.asarray(axis,dtype=float)
        q/=np.linalg.norm(q,axis=1)[:,None]
        r=Run(dict(BASE,name=name,length=length),0,np.column_stack((coords,q))).run(1)[0]
        if (r['status'],r['drops'])!=expected:raise ValueError(r)
        summaries.append(r)
    c=Mechanics(BASE,1)
    c.q[0]=[0,0,17.32,2**-.5,2**-.5,0,0]
    mj.mj_forward(c.m,c.d)
    errs=[]
    for i,addr in enumerate(c.d.contact.efc_address):
        if addr<0:continue
        buf=np.zeros(6)
        mj.mj_contactForce(c.m,c.d,i,buf)
        errs.append(abs(buf[0]-c.d.efc_force[addr]))
    if not errs or max(errs)>1e-6:raise ValueError('Force conversion failed')
    return dict(cases=summaries,force_checks=len(errs),max_force_error_N=max(errs)/1e6)
if __name__=='__main__':
    result=checks()
    dest=ROOT/'checks'/datetime.now().strftime('controls_%y%m%d_%H%M.json')
    with dest.open('x') as f:json.dump(result,f,indent=2)
    print(dest,result['force_checks'],result['max_force_error_N'])

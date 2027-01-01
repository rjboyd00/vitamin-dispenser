"""Isolated symmetric face-on collisions. Measure rebound before comparing contact assumptions."""
from map_270101_1307 import *
def impact(case,us,relative,tau):
    s=fixture(case,'last2',0,us,Center)
    m=s.model;d=s.data;thick=np.ptp(s.vs[0][:,1])
    m.opt.gravity[:]=0
    q=d.qpos[-14:].reshape(2,7);v=d.qvel[-12:].reshape(2,6)
    for j,side in enumerate((-1,1)):
        m.geom('geom'+str(j)).solref[0]=tau
        q[j]=[200,side*(thick+.2)/2,50,1,0,0,0]
        v[j,1]=-side*relative/2
    reached=False;peak=0;force=0;count=0
    plateau=0
    for k in range(round(.008/(us*1.e-6))):
        mj.mj_step(m,d)
        ids=[j for j,c in enumerate(d.contact) if c.efc_address>=0 and c.dist<0]
        if ids:
            reached=True;count+=1
            assert all(set(d.contact[j].geom)=={m.geom('geom0').id,m.geom('geom1').id}for j in ids)
            normal=sum(d.efc_force[d.contact[j].efc_address] for j in ids)*1e-6
            depth=max(-d.contact[j].dist for j in ids)
            if depth>peak:peak=depth;plateau=normal
            force=max(force,normal)
        elif reached:
            return dict(case=case,shape=lib.cases[case]['shape'],mass_g=m.body('p0').mass[0],us=us,incoming_mm_s=relative,
                tau_ms=tau*1000,damping=.335,contact_us=count*us,peak_mm=peak,peak_N=force,
                force_depth_ratio_N_m=plateau/(peak*.001),separation_ratio=(v[1,1]-v[0,1])/relative)
    raise RuntimeError((case,us,relative,tau))
if __name__=='__main__':
    result=[impact(i,us,velocity,tau) for i in (3347,3635,1782,11611,3056,10562) for us in (62.5,31.25,15.625)
        for velocity in (600,1000) for tau in (.001,.0005)]
    with open(ROOT/'impact_270101_1310.csv','x') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)

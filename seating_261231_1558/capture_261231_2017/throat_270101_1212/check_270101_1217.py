"""New starts for two trial prints. Include the upper saddle and classify unresolved attempts."""
from liner_270101_1216 import *
from threading import local
log=local()
class Study(Insert):
    def track(self):
        super().track()
        if self.variant in ('spacer','shelf'):
            for x,y,z in [((-21,-14),(self.face+.5,12.375),(52,54.4)),((14,21),(self.face+.5,12.375),(52,54.4)),
                          ((-6,6),(9.975,12.375),(52,88.25)),((-6,6),(9.975,19.375),(88.25,90.65)),
                          ((-6,6),(16.975,19.375),(77,88.25))]:
                v=np.array([x,y,z])
                self.static.append(box(v.mean(axis=1),np.ptp(v,axis=1)/2))
    def motion(self,key,load):
        code,t,st=super().motion(key,load)
        def body(geom):
            b=self.model.geom(int(geom)).bodyid[0]
            j=self.model.body_jntadr[b]
            return ('fixed' if j<0 else 'pill' if b>=self.model.nbody-self.n else self.model.joint(j).name)
        info=dict(worst_s=round(st[1],6),worst_a=body(st[3]),worst_b=body(st[4]),
                  max_velocity=round(st[6],3),end_deg='',gap_160='',gap_end='',turn_highest='')
        if not code:
            i=self.model.joint('drum').qposadr[0]
            gl=self.model.joint('gl').qposadr[0]
            z=[]
            for j,pos in enumerate(t[160,-self.n*7:].reshape(self.n,7)):
                v=self.vs[j]@rotation(pos[3:]).T+pos[:3]
                if v[:,1].min()<self.face and v[:,1].max()>-12.375 and v[:,2].min()<22:
                    z.append(v[:,2].max())
            info.update(end_deg=round(math.degrees(t[-1,i]),3),gap_160=round(10.1-2*t[160,gl],3),
                       gap_end=round(10.1-2*t[-1,gl],3),turn_highest=round(max(z),3)if z else '')
        log.rows.append(info)
        return code,t,st
def run_next(arg):
    log.rows=[]
    r=trial(arg,Study,('stock','spacer','shelf','inside'))
    for row,info in zip(r,log.rows,strict=True):row.update(info)
    return r
if __name__=='__main__':
    for us in [62.5,125]:
        batch([(i,l,r,us)for l in ('pile','last2')for i in [2074,9013] for r in range(4,24)],
             f'check_{int(us*10)}_270101_1217.csv.gz',run_next,4)

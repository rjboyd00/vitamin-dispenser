"""Select within the discovery set, then test two consecutive commands on new piles."""
from sweep_261230_0200 import *
from tally_261230_0135 import load,collect,clean
import statistics as st

def strict(r):
    return clean(r) and r['seated'] and r['lip_matches'] and str(r['candidate'])==str(r['exits']) and r.get('clear_now',r['tail_clear'])

def rank(rs):
    starts=collect(rs,'pill seed')
    return (-sum(len(v)>=2 and all(map(strict,v[:2])) for v in starts.values()),
            -sum(strict(v[0]) for v in starts.values()), sum(r['drops']>1 for r in rs),
            sum(r['status']!='complete' for r in rs),sum(r['pinch_ms']>=10 for r in rs),
            -sum(strict(r) for r in rs),-sum(r['first_angle']!='' and r['first_angle']<=15 for r in rs),
            sum(min(90,r['first_angle'] if r['first_angle']!='' else 90) for r in rs),sum(r['follower_Nmm'] for r in rs))
def winners(tag):
    groups=collect(load(tag),'design')
    return [k for k, in sorted(groups,key=lambda k:(rank(groups[k]),k))]

class Precision(Handoff):
    def __init__(self,c,*a):
        self.trace={}
        self.shell=vertices(c)
        super().__init__(c,*a)
    def advance(self,goal,speed):
        tq=super().advance(goal,speed)
        if self.steps%round(.002/self.dt)==0:
            q=self.s.q
            for i in np.flatnonzero((q[:,2]<23)&(q[:,2]>12)&(abs(q[:,0])<5)):
                if i in self.departed:continue
                i=int(i)
                t=round(self.d.time,6)
                track=self.trace.setdefault(i,dict(first_low=t))
                if self.closing is not None or 'stable' in track:continue
                if abs(2*(q[i,5]*q[i,6]-q[i,4]*q[i,3]))<.90:
                    track.pop('since',None);continue
                v=self.shell@orientations(q[[i]])[0].T+q[i,:3]
                ok=(np.hypot(v[:,0],v[:,2]).max()<=22.55 and abs(v[:,1]).max()<=self.cfg['span']/2+.05
                    and v[:,2].min()>=self.cfg['seat']-.05 and v[:,1].min()>=self.bound)
                if ok:
                    start=track.setdefault('since',t)
                    if t-start>=.019999:track['stable']=start
                else: track.pop('since',None)
        return tq
    def radial(self):
        r=super().radial()
        i=r['candidate']
        v=self.shell@orientations(self.s.q[[i]])[0].T+self.s.q[i,:3]
        margin=float(v[:,1].min()-self.bound)
        t=self.trace.get(i,{}).get('stable')
        r.update(clear_now=int(margin>=0),tail_margin=round(margin,4),
                 first_stable=t if t is not None else '',trace=json.dumps(self.trace,separators=(',',':')),
                 transfer_ms=round((t-r['lip_time'])*1000,2) if t is not None and r['lip_time']!='' and r['seated'] else '')
        return r

if __name__=='__main__':
    chosen=[k for k in winners('screen') if k in DESIGNS][:12]+['flat','high','low']
    print(chosen,flush=True)
    experiment('follow',[make(p,k) for p in FRESH for k in chosen],range(8201,8204),2,Precision,14)

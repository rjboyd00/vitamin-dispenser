"""An optimistic pencil ray and rigid pose counterexample. No optical or dynamic model."""
from export_270101_1703 import *
from scipy.spatial import ConvexHull
from datetime import datetime

def overlap_margin(p,rad,z):
    # For unit outward normals, positive is inside every halfspace.
    eq=ConvexHull(p[:,[0,2]]).equations
    return -np.max(eq[:,0]*rad+eq[:,1]*z+eq[:,2],axis=0)
def permitted(b,clouds):
    limits=[]
    for p in clouds:
        x,y=p[:,0],p[:,1]
        # x>=ri is a sufficient conservative condition. Remaining bounds exact.
        limits.append([max(b.ri-min(x),max(abs(y)/math.tan(math.radians(b.a))-x)),min(np.sqrt(42**2-y*y)-x)])
    return max(t[0] for t in limits),min(t[1] for t in limits)
def margins(b,mode,offset=0.0,shift=0.,zerr=0.,delta=0.):
    a=math.radians(delta)
    ca,sa=math.cos(a),math.sin(a)
    out=[]
    for p in seeded(b,mode):
        v=p+[shift,0,0]
        v=v@np.array([[ca,sa,0],[-sa,ca,0],[0,0,1]])
        out.append(float(overlap_margin(v,b.mid+offset,b.T+.5+zerr)))
    return out
def scan(b,mode,offset):
    clouds=seeded(b,mode)
    lo,hi=permitted(b,clouds)
    # Vary common radial position, whole pocket rotation, and tiny beam placement errors.
    # Sweep errors together with pose, no sampling or probabilities implied.
    shifts=np.linspace(lo,hi,201)
    da=np.arange(-2,2.0001,.5)
    zs=np.array([-.2,0,.2]);rs=np.array([-.2,0,.2])
    allm=[]
    for angle in da:
        a=np.radians(angle)
        e=[]
        for p in clouds:
            p=p.copy()
            p[:,0]=p[:,0]*np.cos(a)-p[:,1]*np.sin(a)
            eq=ConvexHull(p[:,[0,2]]).equations
            val=eq[:,0,None,None,None]*(b.mid+offset+rs[None,:,None]-shifts[:,None,None]*np.cos(a))+eq[:,1,None,None,None]*(b.T+.5+zs[None,None,:])+eq[:,2,None,None,None]
            e.append(-np.max(val,axis=0))
        allm.append(np.max(e,axis=0))
    result=np.asarray(allm)
    return dict(mode=mode,offset_mm=offset,allowable_common_shift_mm=[lo,hi],n_grid=int(result.size),min_margin_mm=result.min(),max_margin_mm=result.max(),misses=int((result<0).sum()),hits=int((result>=0).sum()))
if __name__=='__main__':
    data={}
    for b in fixtures:
        lo,hi=permitted(b,seeded(b,'edge'))
        assert lo<.12<hi
        data[b.case]=dict(shift_range_mm=[lo,hi],nominal_edge=margins(b,'edge'),shifted_edge=margins(b,'edge',shift=.12),grids=[scan(b,m,o) for m in ('solo','edge','rider')for o in (0.,1.5)])
    with (here/('beam_'+datetime.now().strftime('%y%m%d_%H%M')+'.json')).open('x') as f:json.dump(data,f,indent=2)
    for i,r in data.items():
        print(i,r['shift_range_mm'],r['shifted_edge'])
        for q in r['grids']:print(q['mode'],q['offset_mm'],round(q['min_margin_mm'],3),round(q['max_margin_mm'],3),q['misses'],q['hits'])


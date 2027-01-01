"""Counterexample generator. Same ray projection can be produced by two separated copies."""
from exercise_270101_1507 import OUT,np,pd
from scipy.spatial.transform import Rotation
events=pd.read_csv(OUT/'events_270101_1507.csv.gz')
status=pd.read_csv(OUT/'stream_270101_1511.csv')
rows=[]
with np.load(OUT/'outlet_270101_1504.npz')as a,np.load(OUT/'outlet_270101_1506.npz')as b:
    for e in events.query('lower==1').itertuples(index=False):
        d=a if e.event<262 else b
        k=str(e.event)
        t=d[k+'index'];q=d[k+'q'];v=d[k+'vertices']
        j=np.where((q[:,:,2]<-32).any(axis=0))[0];assert len(j)==1
        p=q[:,int(j[0])]
        xyz=v@Rotation.from_quat(p[:,[4,5,6,3]]).as_matrix().transpose(0,2,1)+p[:,None,:3]
        active=(xyz[:,:,2].min(axis=1)<=-31)&(xyz[:,:,2].max(axis=1)>=-34)
        pts=xyz[active]
        x=pts[:,:,0];w=np.ptp(x)
        dx1=-.25-x.max();dx2=.25-x.min()
        margin=min(7-w-.25,15.2-np.max(abs(pts[:,:,1])))
        # Two disjoint X envelopes. All YZ coordinates, hence all binary ray states, are unchanged.
        assert np.isclose(np.min(x+dx2)-np.max(x+dx1),.50)
        accepted=(status[status.event==e.event].result=='optical candidate').all()
        rows.append(dict(event=e.event,case=e.case,shape=e.shape,span_x=w,dx1=dx1,dx2=dx2,min_wall_mm=margin,
                         fits=margin>.1,signal_candidate=accepted))
q=pd.DataFrame(rows)
q.to_csv(OUT/'overlap_270101_1511.csv',index=False,mode='x')
print(q[q.fits & q.signal_candidate].groupby('shape')['case'].agg(['size','nunique']))

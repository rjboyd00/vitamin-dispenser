"""Shallow entrance banks as applied to the unchanged upstream fingers, slide, and housing."""
from handoff_270101_1534 import *
def main():
    p=specs()
    def pts(i):return np.array(p[i]['points'])
    pair=[]
    for i in [79,80,82,83,109,110]:
        v=pts(i)
        assert np.any(abs(v[:,1]+21.675)<1e-4)
    hood=pts(83)
    z0=hood[abs(hood[:,1]+21.675)<1e-4,2].min()
    z1=hood[abs(hood[:,1]+12.675)<1e-4,2].min()
    guides=pts(80)
    x=guides[abs(guides[:,1]+21.675)<1e-4]
    outer=[x[abs(x[:,0]-u)<1e-4,2].max()for u in [9.65,16.]]
    assert abs(outer[0]-31.5929)<1e-4
    t=pts(110);a=t[abs(t[:,1]+21.675)<1e-4]
    assert all(abs(a[abs(a[:,0]-u)<1e-4,2].max()-(27.2+1.2*(u-1.8)))<1e-4 for u in (3.65,6.7))
    for side in (25,51):assert abs(pts(side)[:,2].min()-25.1)<1.e-4
    ids,_=panel()
    parts=[Section(i,angle,offset) for i in ids for angle in range(0,91,15) for offset in [0.,.3]]
    records=[]
    for m in [.25,.4,.50,.55,.60,.65,.70,.75,1.,1.20]:
        high=lambda x:27.2+m*(x-1.8)
        low=lambda x:24+m*(x-1.8)
        joint=dict(slope=m,angle_deg=np.rad2deg(np.arctan(m)),finger_drop_inner=(1.2-m)*1.85,
           finger_drop_outer=(1.2-m)*4.90,matching_finger_min_web=27.2+m*1.85-1.9-23.4,
           outer_step_in=high(9.65)-outer[0],outer_step_out=high(16)-outer[1],hood_in=z0-high(16),
           hood_out=z1-low(16),shoulder_bridge=low(4.875)-25.1,ideal_lateral=9*m/(3.2/9),
           thin_wall_at_lip=24.-(22.65+.5))
        records.append(joint)
        support=np.array([np.max(24.+m*np.maximum(0.,abs(q.x)-1.8)-q.z) for q in parts])
        for g in [3.3,2.7,2.6,2.4,2.2]:
            line_x=np.array([1.8,g/2+2.2,4.875])
            height=23.3+np.clip(line_x-g/2,0.,2.2)*S
            step=height-low(line_x)
            peak=max(step)
            jaw=np.array([q.jaw(g)for q in parts])
            delta=jaw-support
            pair.append(dict(slope=m,gap=g,worst_x=line_x[np.argmax(step)],height_jump=peak,
                 versus_continued_slope=peak+.24,retained=np.isfinite(jaw).sum(),
                 projected_uphill=(delta>1.e-6).sum(),projected_peak=max(delta)))
    table('banks',records);table('seams',pair)
if __name__=='__main__':main()

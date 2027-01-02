"""Solid checks of the dry fixture against reference openings, bridge jaws and machine housing."""
from fixture_270101_1604 import *
from scipy.spatial import ConvexHull
from collections import defaultdict

def extruded(points):
    xz=np.unique(points[:,[0,2]].round(5),axis=0)
    assert len(xz)*2==len(points)
    return section(xz[ConvexHull(xz).vertices].tolist(),float(points[:,1].min()),float(points[:,1].max()))
def evaluate(rig):
    base=rig.frame();lid=rig.lid()
    allposes=cq.Compound.makeCompound([base,lid,rig.floor(sweep=True,handle=True)])
    b=bounds(allposes)
    ref=np.load(ROOT/'reference_270101_1600.npz')
    gaps={};jaws=defaultdict(list);counts=defaultdict(int)
    for name in ref.files:
        j,bod,meshid,state=map(int,name[1:].split('_'))
        p=ref[name];lo=p.min(0);hi=p.max(0)
        counts[bod]+=1
        if bod==4:
            if j==145:assert np.allclose([lo,hi],[[-22,-14.8,-22],[22,-12.375,22]])
            if meshid==83:
                assert np.allclose([lo,hi],[[-4.58,-12.20,12.95],[4.58,3.105,17.7]])
                # Compare to the plate's contact surface along one complete transverse cut.
                flat=extruded(p)
                assert interference(flat,rig.floor())>flat.Volume()-.0001
            if meshid in (105,106):
                rib=extruded(p)
                assert interference(rib,rig.floor())>rib.Volume()-.0001
            if meshid in (102,103):
                wall=extruded(p).intersect(box((-7,7),(-14,19),(18.70,22)))
                assert interference(wall,lid)>wall.Volume()-.0001
            continue
        if bod in (5,6):
            jaws[bod].append(p);continue
        if bod==1:
            assert hi[1]<-42
            continue
        if bod in (2,3):
            assert hi[1]+2.7<-22
            continue
        assert bod==0
        if j==18:
            assert np.allclose([lo,hi],[[-31,15.2,-31],[31,19.2,52]])
            solid=rig.wall(22.15)
        else:
            sep=max(np.maximum(b[0]-hi,lo-b[1]))
            if sep>.55:continue
            solid=extruded(p)
        assert interference(allposes,solid)<1.e-6,j
        gaps[j]=allposes.distance(solid)
    for bod,p in jaws.items():
        cloud=np.vstack(p)
        assert len(p)==2
        sweep=box(*zip(cloud.min(0),cloud.max(0)))
        assert interference(sweep,allposes)<1.e-6
        gaps['jaw'+str(bod)]=allposes.distance(sweep)
    assert min(gaps.values())>.3499
    return dict(geoms_by_body=dict(counts),near_housing_distances_mm=gaps)
if __name__=='__main__':
    result=evaluate(Coupon())
    with (ROOT/'clearances_270101_1605.json').open('x')as f:json.dump(result,f,indent=2)
    print(result)

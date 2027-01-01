"""Verify full-drum pairs and compare against shortened examples. No dynamics."""
from fit_270101_1212 import *
from collections import Counter
def area():
    limits()
    for i in (122,126):
        v=part(i)
        assert np.allclose(np.abs(v[[0,2]][:,[0,2]]),[[3.355,12.95],[4.8,14.395]],rtol=0,atol=1e-5)
    for i in (123,127):
        v=part(i)
        assert np.allclose(np.abs(v[[0,2]][:,[0,2]]),[[4.8,14.395],[4.8,18.561]],rtol=0,atol=1e-5)
    for i in (124,128):
        v=part(i)
        assert np.allclose(np.abs(v[[0,2]][:,[0,2]]),[[4.8,18.561],[5.7352,21.23929]],rtol=0,atol=1e-5)
    # Outward-rounded strips between the faces, then the entire circular cap above 21.239.
    bottom=(14.3951-12.9499)*(6.711+9.601)/2
    wall=(18.5611-14.3949)*9.601
    flare=(21.2394-18.5609)*(9.601+11.48)/2
    cap=22**2*math.acos(21.239/22)-21.239*math.sqrt(22**2-21.239**2)
    assert bottom+wall+flare+cap<86
    return 86.
def signed_volume(v,faces):
    a,b,c=v[faces].transpose((1,0,2))
    return abs(np.einsum('ij,ij->',a,np.cross(b,c))/6)
def main():
    cat=Catalog(extended=True);a=area()
    with (HERE/'witnesses_270101_1212.csv').open() as f: old=list(csv.DictReader(f))
    out=[]
    for prev in old:
        i=int(prev['id']);v=cat.vertices(i).astype(float)
        g=float(prev['min_gap'])
        fit,pair=search(v,24.75,g)
        verify(v,24.75,fit,pair,g)
        assert bool(fit)==bool(int(prev['stock_single']))
        assert pair or not int(prev['short_double'])
        # A necessary volume bound requires actual closed meshes. Only apply the volume argument
        # to the specific capsule examples and check the oriented triangles, not proxy mass.
        out.append(dict(id=i,stock_single=int(bool(fit)),stock_double=int(bool(pair)),stock_pair=json.dumps(pair),single_pose=json.dumps(fit)))
        if i in (12519,12590):
            faces=cat.faces(i);vol=signed_volume(v,faces)
            edges=Counter((int(f[j]),int(f[(j+1)%3])) for f in faces for j in range(3))
            assert all(vv==1 and edges[b,a]==1 for (a,b),vv in edges.items())
            assert 2*vol>a*24.75+1
            print(i,vol,2*vol,a*24.75)
    for name,weights in [('geometries',[1]*len(old)),('distinct registry',[int(bool(r['registry_ids']))for r in old]),('registry IDs',[len(r['registry_ids'].split())for r in old])]:
        print(name, 'n',sum(weights),'doubles',sum(w*r['stock_double']for w,r in zip(weights,out)),
              'end to end',sum(w*('axial' in r['stock_pair'])for w,r in zip(weights,out)))
    if '--save' in sys.argv:
        with (HERE/'stock_270101_1214.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
if __name__=='__main__':main()


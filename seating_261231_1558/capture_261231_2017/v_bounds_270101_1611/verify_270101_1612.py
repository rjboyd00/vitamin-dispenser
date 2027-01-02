"""Rebuild support slopes, vertex placements, and box corner placements from the saved rows."""
from bounds_270101_1611 import D, lib, csv, np, product, group17
def read(stem):
    with next(D.glob(stem+'_*.csv')).open()as f:return list(csv.DictReader(f))
def gaps(points):
    x,y,z=points.T
    side=min(3.385-abs(x));end=min(min(y+12.20),min(3.105-y))
    assert min(z-17.70)>-1.e-7 and min(z-17.70-.65/1.885*(x-1.5))>-1.e-7 and min(z-17.70-.65/1.885*(-x-1.5))>-1.e-7
    return np.minimum(min(side,end),[22.-np.linalg.norm(points[:,[0,2]],axis=1).max(),22.4566-max(np.hypot(x,z)),22.85-max(z)])
def pair(a,b,d):
    axis=['side','end','stack'].index(d)
    assert abs(b[:,axis].min()-a[:,axis].max()-.25)<1e-7
    return gaps(np.vstack([a,b]))
def check():
    data=read('bounds');w=read('placements');names=['drum','cover','slide']
    assert len(data)==12773 and [int(r['case_id'])for r in data]==list(range(len(data)))
    assert set(int(r['case_id'])for r in data if r['in89']=='1')==set(group17)
    witnesses=set()
    for r in w:
        i=int(r['case_id']);v=lib.vertices(lib.cases[i]['id']).astype(float)
        v-=(v.max(0)+v.min(0))*.5
        def one(s,sign):
            dx,dy=float(r['dx']),float(r['dy']);f=float(r['sign_'+s])
            return v[:,[0,2,1]]*[1,-f,f]+[sign*dx,(3.105-12.2)/2+sign*dy,float(r['z_'+s])]
        g=pair(one('a',-1),one('b',1),r['method'])
        assert np.max(np.abs(g-[float(r[k])for k in names]))<1e-7
        for k in names:
            if float(r[k])>=.25:witnesses.add((i,k,r['method']))
    checked=0
    for i,r in enumerate(data):
        dims=dict(zip('wlt',[float(r[k+'_mm'])for k in ('width','length','thickness')]))
        for j,k in enumerate(names):
            assert {x for x in r[k+'_pair'].split('|')if x}=={d for d in ('side','end','stack')if (i,k,d) in witnesses}
            for code in filter(None,r[k+'_box'].split('|')):
                order,d=code.split('-');axis=['side','end','stack'].index(d)
                span=np.array([dims[q]for q in order])
                corners=np.array(list(product((-.5,.5),repeat=3)))*span
                step=np.zeros(3);step[axis]=(span[axis]+.25)/2
                cols=corners[:,0]
                rise=np.maximum(0.,(abs(cols).max()+step[0]-1.5)*.65/1.885)
                verts=corners+[0,(3.105-12.20)/2,17.70+rise+span[2]/2+step[2]]
                assert pair(verts-step,verts+step,d)[j]>=.25-1e-7
                checked+=1
    print(len(w),'vertex pairs and',checked,'positive box witnesses across envelopes')
    for k in names:
        print(k,[(name,sum(bool(r[k+'_'+name])for r in data))for name in ('box','pair')])
        print('both face fits for allowances at 0.1, 0.25 and 0.35 mm',[(sum(float(r[k+'_both_gap'])>=x for r in data),sum(float(r[k+'_both_gap'])>=x and r['in89']=='1'for r in data))for x in (.1,.25,.35)])
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    check()

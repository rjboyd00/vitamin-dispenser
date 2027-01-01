"""Rebuild the historic stock drum movie from the same input as the original four-exit case."""
from drums_270101_1204 import *
import gzip
def surface(model,j):
    g=model.geom(j)
    if int(g.type[0])==7:
        h=int(g.dataid[0]);a=model.mesh_vertadr[h];b=model.mesh_faceadr[h]
        v=model.mesh_vert[a:a+model.mesh_vertnum[h]].astype(float)
        f=model.mesh_face[b:b+model.mesh_facenum[h]].astype(int)
    elif int(g.type[0])==6:
        v=g.size*np.array([[a,b,c]for c in (-1,1)for b in (-1,1)for a in (-1,1)])
        f=np.array([[a,b,c]for i,j,k,l in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]for a,b,c in [(i,j,k),(i,k,l)]])
    elif int(g.type[0])==5:
        n=48;r,h=g.size[:2];ang=np.arange(n)*2*np.pi/n
        v=np.array([(r*np.cos(t),r*np.sin(t),z)for z in (-h,h) for t in ang])
        f=np.array([face for j in range(n) for k in [(j+1)%n] for face in [(j,k,k+n),(j,k+n,j+n)]]+
                   [face for j in range(1,n-1)for face in [(0,j+1,j),(n,j+n,j+n+1)]])
    else:
        assert int(g.type[0])==3
        r,length=g.size[:2];v=[];f=[];n=24
        for sign in [-1,1]:
            for a in np.linspace(-np.pi/2,0,7) if sign<0 else np.linspace(0,np.pi/2,7):
                for k in range(n):
                    b=2*np.pi*k/n
                    j0=len(v);next1=j0+1 if k<n-1 else j0+1-n
                    if j0>=n:f.extend([(j0-n,next1-n,next1),(j0-n,next1,j0)])
                    v.append([r*np.cos(a)*np.cos(b),r*np.cos(a)*np.sin(b),sign*length+r*np.sin(a)])
        v=np.array(v);f=np.array(f)
    v=v@rotation(g.quat).T+g.pos
    assert f.min()>=0 and f.max()<len(v)
    return v.round(5).tolist(),f.tolist()

def motion():
    s=setup(2074,'line-wing','pile',0);rng=seed(2074,'pile',0)
    code,tr,st=s.motion(rng,'pile',stride=20)
    assert code==0 and len(tr)==533
    score1=score(s,code,tr[::2],st)
    with closing(read())as conn:assert score1.tobytes()==single(conn,2074,NAMES.index('line-wing'),'pile',0).tobytes()
    cross=st[7+s.n:7+2*s.n].tolist()
    assert sum(x>0 for x in cross)==4
    m=s.model;d=s.data;geoms=[];frames=[]
    for j in range(m.ngeom):
        g=m.geom(j);b=int(g.bodyid[0]);v,f=surface(m,j)
        if b==0 and j not in (20,21,22):continue
        if b==1:continue
        if b==4 and int(g.type[0])==5 and np.mean(np.array(v)[:,1])>0:continue
        geoms.append(dict(name='drum'+str(j),b=b,v=v,f=f))
    for k,row in enumerate(tr):
        d.qpos[:]=row
        mj.mj_forward(m,d)
        p=np.column_stack((d.xpos,d.xquat))
        assert np.allclose(p[-5:,:3],row[-35:].reshape(5,7)[:,:3])
        frames.append([5*k,p.round(7).tolist()])
    return dict(geoms=geoms,frames=frames,cross=cross)
if __name__=='__main__':
    run=motion()
    print('Crossings',run['cross'])
    with gzip.open(folder/'stock_270101_1207.json.gz','xt')as f:json.dump(run,f,separators=(',',':'),allow_nan=False)


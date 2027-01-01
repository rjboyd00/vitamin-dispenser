"""Additional pairs facing opposite directions at opposite corners, flat, with one-degree yaw."""
from shelf_270101_1216 import *
def skew(v,cell,g):
    # Place in lower-left corner. Require all projected points strictly on one side
    # of a line through the cell center, then rotate the copy by 180 degrees.
    t=np.deg2rad(np.arange(360))[:,None]
    c,s=np.cos(t),np.sin(t)
    x=v[:,0]*c-v[:,2]*s
    y=v[:,2]*c+v[:,0]*s
    z=-v[:,1]
    left=cell.half-g-EPS
    lower=cell.span/2-g-EPS
    ox=-left-x.min(1)
    oy=-lower-y.min(1)
    x+=ox[:,None]; y+=oy[:,None]
    valid=(x.max(1)<=left)&(y.max(1)<=lower)
    if not valid.any():return
    ids=np.flatnonzero(valid)
    x,y=x[ids],y[ids]
    # A flat placement approaching the left or lower boundary has nonpositive
    # separating normal components. Use a 1-degree angular grid to try witnesses.
    a=np.radians(np.arange(91))
    proj=x[:,:,None]*np.cos(a)+y[:,:,None]*np.sin(a)
    clearance=-2*proj.max(1)
    for k in np.argsort(-clearance.max(1)):
        j=int(clearance[k].argmax())
        if clearance[k,j]<g+EPS:break
        low=max(cell.floor+g+EPS-z.min(),9.595+math.sqrt(2)*(g+EPS)+(abs(x[k])-z).max())
        hi=(np.sqrt((R-g-EPS)**2-x[k]**2)-z).min()
        if hi<low:continue
        height=(low+hi)/2
        p=np.c_[x[k],y[k]+cell.mid,z+height]
        q=np.c_[-x[k],-y[k]+cell.mid,z+height]
        n=np.array([math.cos(a[j]),math.sin(a[j]),0.])
        gap=(q@n).min()-(p@n).max()
        assert min(gap,cell.margin(p),cell.margin(q))>=g
        i=ids[k]
        return dict(yaw=int(i),cx=ox[i],cy=cell.mid+oy[i],cz=height,normal_angle=j,pair_gap=gap,wall_gap=cell.margin(p))
def main():
    cat=Catalog(extended=True)
    with (HERE/'shelf_270101_1216.csv').open()as f:rows=list(csv.DictReader(f))
    out=[]
    for r in rows:
        if not r['shape'] in ('triangle','pentagon','trapezoid','kite','pear','shield','teardrop','diamond'):continue
        if r['valid']!='1' or r['guided_volume_excludes_two']=='1':continue
        v=cat.vertices(int(r['id'])).astype(float)
        cell=sizes(*np.ptp(v,axis=0))[-1]
        for g in (.20,.05,.005):
            result=skew(v,cell,g)
            if result:
                out.append(dict(id=r['id'],shape=r['shape'],tier=g,**result))
                break
    from collections import Counter
    print(Counter((r['tier'],r['shape'])for r in out))
    print(out[:3])
    if out and '--save'in sys.argv:
        with (HERE/'opposed_270101_1218.csv').open('x',newline='')as f:
            w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
if __name__=='__main__':main()

"""Build one actual convex proxy per unique normalized outline and axis tuple."""
from palette_261229_2333 import *
from profiles_261229_2304 import vertices
from scipy.spatial import ConvexHull
def write(folder,name,rows,stamp):
    with (folder/f'{name}_{stamp}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def main():
    # Functions imported locally to allow geometric postprocessing without MuJoCo.
    core=['R71','U051','A150']
    kit=core+['U028','U061','U071','A114','A138']
    allrows,rows=registry()
    dims=geometry(rows)
    t=datetime.now().strftime('%y%m%d_%H%M')
    out=ROOT/f'bodies_{t}';out.mkdir()
    first=pick(dims,core);second=pick(dims,kit[3:])
    assigned=np.where(first!='',first,second)
    assert sum(first!='')==7622 and sum(assigned!='')==12889
    sensit=[]
    for relax in [-.2,0,.2]:
        for ks in [core,kit]:
            ok=pick(dims,ks,relax)!=''
            sensit.append(dict(drums=len(ks),slack_change_mm=relax,count=int(ok.sum()),fraction=ok.mean()))
    print(sensit,flush=True)
    write(out,'clearance',sensit,t)
    atlas={};info=[];points=[];faces=[];matches=[];count=0;fcount=0
    for r,(l,w,h),k,base in zip(rows,dims,assigned,first):
        shape={'oblong':'caplet','quadrilateral':'square'}.get(r['shape'],r['shape'])
        if r['form']=='softgel':shape='softgel'
        elif r['form'] in ('hard_capsule','capsule'):shape='capsule'
        key=(shape,l,w,h)
        if key not in atlas:
            model_id=len(atlas)
            atlas[key]=model_id
            v=vertices(dict(shape=shape,length=l,diameter=w,thickness=h))
            hull=ConvexHull(v)
            tr=hull.simplices.copy()
            a,b,c=v[tr].transpose(1,0,2)
            rev=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(axis=1)<0
            tr[rev]=tr[rev][:,[0,2,1]]
            assert hull.volume>0 and np.allclose(np.ptp(v,axis=0),[w,h,l])
            info.append(dict(mesh_id=model_id,outline=shape,L_mm=l,W_mm=w,H_mm=h,
                first_vertex=count,n_vertices=len(v),first_face=fcount,n_faces=len(tr),mm3=round(hull.volume,5)))
            points.append(v);faces.append(tr);count+=len(v);fcount+=len(tr)
        radius=''
        if k:
            y,x,z,g=DRUMS[k]
            v=points[atlas[key]]
            a=v[:,2] if stands(k) else v[:,1]
            radius=max(np.hypot(v[:,0],22-z+a-a.min()))
            assert radius<=22.300001 and np.ptp(v[:,0])<x
        matches.append(dict(**r,mesh_id=atlas[key],set3=base,set8=k,outer_radius_mm=round(radius,4) if k else ''))
    write(out,'map',matches,t);write(out,'hulls',info,t)
    write(out,'pockets',[dict(key=k,span_mm=y,width_mm=x,depth_mm=z,lane_mm=g,placement='upright' if stands(k) else 'lengthwise') for k,(y,x,z,g) in DRUMS.items()],t)
    write(out,'omitted',[r for r in allrows if r['flag']!='ok'],t)
    np.savez_compressed(out/f'meshes_{t}.npz',vertices=np.vstack(points).astype('float32'),faces=np.vstack(faces).astype('uint16'))
    print(out,len(info),'bodies',len(matches),'rows',count,'vertices',fcount,'faces',flush=True)
if __name__=='__main__':main()

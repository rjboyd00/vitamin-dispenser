"""Reload every original 125 us static guide and check compiled contact vertices."""
from shoulder_270101_1201 import *
import json

def verify(arm,job):
    i,l,r,us=job
    q=relabel(getrig(arm,AXES[0],i,l,r,us))
    q.switch(1,1,1)
    q.validate()
    doc=ET.fromstring(q.xml)
    err=0.
    profiles=[]
    for s in (-1,1):
        rail=[]
        for key in ['flare','neck']:
            name='guide_'+key+str(s)
            g=q.model.geom(name)
            assert g.contype[0]==2 and g.conaffinity[0]==1 and q.groups[g.id]==4
            mesh=g.dataid[0]
            start=q.model.mesh_vertadr[mesh]
            vertices=q.model.mesh_vert[start:start+q.model.mesh_vertnum[mesh]]
            R=np.empty(9)
            mj.mju_quat2Mat(R,g.quat)
            actual=vertices@R.reshape(3,3).T+g.pos
            requested=readmesh(doc,name)[1]
            ds=np.linalg.norm(actual[:,None]-requested[None],axis=2)
            err=max(err,ds.min(0).max(),ds.min(1).max())
            assert err<.0001,(job,arm.name,name,err)
            for y in sorted(set(requested[:,1])):
                if key=='neck' and y==requested[:,1].min():continue
                inward=[s*min(s*requested[(requested[:,1]==y)&(requested[:,2]==z),0]) for z in [0.,17.]]
                rail.append([float(y),*map(float,inward)])
        profiles.append(rail)
    return dict(case=i,load=l,rep=r,variant=arm.name,error_mm=float(err),clearance=check(q),rails=profiles)

def illustration(rows):
    take=[r for r in rows if r['case']==9013 and r['rep']==601 and r['load']=='last2']
    assert len(take)==3
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="494" viewBox="0 0 1000 494">',
       '<rect width="1000" height="494" fill="#f5f8f8"/><g font-family="Arial,sans-serif" fill="#163748">',
       '<text x="22" y="35" font-size="24" font-weight="bold">Where the inlet narrows</text>',
       '<text x="22" y="64" font-size="16">Triangle 9013 · two tablets · start 601. Looking down on the track. Feed moves from top to bottom.</text>']
    for j,row in enumerate(take):
        u=170+j*330
        name=['Existing long roller','Later bends','Staggered bends'][j]
        a.append(f'<text x="{u}" y="102" font-size="19" text-anchor="middle" font-weight="bold">{name}</text>')
        a.append(f'<path d="M {u} 126 v 291" fill="none" stroke="#9aafb5" stroke-dasharray="4 4"/>')
        for rail in row['rails']:
            for index,col in [(2,'#dd722b'),(1,'#00756e')]:
                pts=' '.join(f'{u+p[index]*5.4:.2f},{126+(p[0]-rail[0][0])*5.4:.2f}' for p in rail)
                a.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="3.1"/>')
        pct=[100*(p[1][0]-p[0][0])/(p[-1][0]-p[0][0])for p in row['rails']]
        a.append(f'<text x="{u}" y="443" font-size="16" text-anchor="middle">Bend locations {pct[0]:.1f}% and {pct[1]:.1f}%</text>')
    a+=['<text x="22" y="477" font-size="16" fill="#00756e">Teal shows the floor edge.</text><text x="245" y="477" font-size="16" fill="#a84c12">Orange shows the upper wall at 17 mm.</text><text x="579" y="477" font-size="16">Lines coincide on the original. Roller omitted.</text></g></svg>']
    (OUT/'profiles_270101_1205.svg').write_text(''.join(a))

if __name__=='__main__':
    rows=[verify(a,j)for j in grid(125,[601,602,603])for a in [rollers[0],*arms]]
    print('checked',len(rows),'max error',max(r['error_mm']for r in rows))
    (OUT/'surfaces_270101_1205.json').open('x').write(json.dumps(rows))
    illustration(rows)

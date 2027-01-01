"""Assemble actual archived convex proxies and preserve every source ID and mass."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,sys,json,hashlib
import numpy as np
from scipy.spatial import ConvexHull
from catalog_261231_1610 import STAMP, HERE, Catalog

ROOT=HERE.parents[1]
T=ROOT/'tilt_study_261229_2329'
P=ROOT/'product_study_261229_2304'
S=ROOT/'shape_study_261229_2029'
D=HERE.parent
H=T/'bodies_261229_2339'
sys.path.insert(0,str(T/'source'))
from profiles_261229_2304 import vertices, DATA

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (HERE/f'{name}_{STAMP}.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def proxy(s,l,w,h):
    return round((.0005 if s in ('capsule','softgel') else .00085)*l*w*h,6)
def generate(s,l,w,h):
    if s in ('cylinder','flat_oval','ellipsoid'):
        a=np.arange(48)*np.pi/24
        if s=='ellipsoid':
            q=np.array([[w/2*np.cos(u)*np.cos(v),h/2*np.sin(v),l/2*np.sin(u)*np.cos(v)]
                        for u in a for v in np.linspace(-np.pi/2,np.pi/2,25)])
            return np.unique(q.round(9),axis=0)
        if s=='flat_oval':
            r=w/2-.02
            return np.array([[(w/2-r)*np.sign(np.cos(u))+r*np.cos(u),y,(l/2-r)*np.sign(np.sin(u))+r*np.sin(u)]
                             for y in (-h/2,h/2) for u in a])
        return np.array([[w/2*np.cos(u),y,l/2*np.sin(u)] for y in (-h/2,h/2) for u in a])
    return vertices(dict(shape=s,length=l,diameter=w,thickness=h))
def facets(v):
    hull=ConvexHull(v)
    f=hull.simplices.copy()
    a,b,c=v[f].astype(float).transpose(1,0,2)
    inv=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(axis=1)<0
    f[inv]=f[inv][:,[0,2,1]]
    return f.astype('uint16'),hull.volume
def configs(x):
    if isinstance(x,dict):
        if all(k in x for k in ['mass','length','shape','diameter']):yield x
        else:
            for a in x.values():yield from configs(a)
    elif isinstance(x,list):
        for a in x:yield from configs(a)
def dims(c):
    s,l,w,h=c['shape'],c['length'],c['diameter'],c.get('thickness')
    if s=='round' and h is None:return ('cylinder',w,w,l)
    return (s,l,w,h or w)

class Atlas:
    def __init__(self):
        self.rows=[];self.cloud=[];self.faces=[]
        self.by_key={};self.by_code={};self.by_hash={}
        self.nv=self.nf=0
        self.links=[];self.ranks=[];self.masses=defaultdict(set)

    def add(self,k,mid=-1,v=None,f=None,vol=None):
        s,l,w,h=k
        if k in self.by_key:return self.by_key[k]
        if v is None:
            v=generate(*k).astype('<f4')
            f,vol=facets(v)
        assert np.allclose(np.ptp(v,axis=0),[w,h,l],rtol=0,atol=4e-6),k
        assert np.max(abs(v.min(axis=0)+v.max(axis=0)))<4e-6
        assert np.isfinite(v).all() and f.max()<len(v) and vol>0
        code=hashlib.sha256(v.tobytes()).hexdigest()
        if code not in self.by_hash:
            i=len(self.rows)
            self.by_hash[code]=i
            row=dict(id=i,mesh_id=mid,shape=s,label='',width_mm=w,thickness_mm=h,length_mm=l,
                     mass_g=0,mass_proxy=1,geometry_proxy=1,dynamic=0,named=0,selected=0,tilt=0,
                     current=0,stress=0,mass_conflict=0,aliases=0,first_vertex=self.nv,n_vertices=len(v),
                     first_face=self.nf,n_faces=len(f),volume_mm3=round(vol,6),vertex_sha256=code,
                     mass_basis='',preferred_code='')
            self.rows.append(row);self.ranks.append(-1)
            self.cloud.append(v);self.faces.append(f)
            self.nv+=len(v);self.nf+=len(f)
        idx=self.by_hash[code];self.by_key[k]=idx
        return idx

    def link(self,k,origin,code,label,mass,basis,path,*,mid=-1,source='',dyn=False,named=False,tilt=False,current=False,stress=False,rank=0):
        i=self.add(k)
        r=self.rows[i]
        proxy_mass=basis not in ('label','reported supplement')
        self.links.append(dict(id=i,origin=origin,code=code,mesh_id=mid,shape=k[0],length_mm=k[1],width_mm=k[2],thickness_mm=k[3],
                          label=label,mass_g=mass,mass_proxy=int(proxy_mass),mass_basis=basis,dynamic=int(dyn),named=int(named),
                          tilt=int(tilt),current=int(current),stress=int(stress),source_file=str(path.relative_to(ROOT)),source=source))
        self.by_code[code]=i
        self.masses[i].add(round(mass,7))
        for key,val in [('dynamic',dyn),('named',named),('tilt',tilt),('current',current),('stress',stress),('selected',dyn or named)]:
            if val:r[key]=1
        if rank>self.ranks[i]:
            r.update(label=label,preferred_code=code,mass_g=mass,mass_proxy=int(proxy_mass),mass_basis=basis)
            self.ranks[i]=rank
        r['aliases']+=1
        r['mass_conflict']=int(len(self.masses[i])>1)

    def archived(self):
        data=np.load(H/'meshes_261229_2339.npz')
        v,f=data['vertices'],data['faces']
        meta=read(H/'hulls_261229_2339.csv')
        assert len(meta)==12505
        registry={}
        for n,d in enumerate(meta):
            a,b=int(d['first_vertex']),int(d['first_face'])
            k=(d['outline'],float(d['L_mm']),float(d['W_mm']),float(d['H_mm']))
            assert int(d['mesh_id'])==n
            self.add(k,n,v[a:a+int(d['n_vertices'])],f[b:b+int(d['n_faces'])],float(d['mm3']))
            registry[n]=k
        assert len(self.rows)==12502
        mapping=H/'map_261229_2339.csv'
        for r in read(mapping):
            n=int(r['mesh_id']);k=registry[n]
            assert tuple(float(r[x]) for x in ['length','width','thickness'])==k[1:]
            self.link(k,'Korean registry','kr'+r['id'],'Korea '+r['id'],proxy(*k),'box volume proxy',mapping,mid=n)
        assert len(self.links)==24091

    def tilt(self):
        file=T/'tables_261229_2352/per_shape_261229_2352.csv'
        data={r['pill']:r for r in read(file)}
        for code,d in data.items():
            k=(d['shape'],float(d['length']),float(d['width']),float(d['thickness']))
            m=float(d['mass_g'])
            iskr=code.startswith('kr')
            if iskr:
                assert self.by_code[code]==self.by_key[k] and np.isclose(m,proxy(*k))
            basis=('box volume proxy' if iskr else 'label' if code.startswith('jp') or code in ('far10','far5') else
                   'reported supplement' if code.startswith('B') else 'assumed or cross-market')
            self.link(k,'tilt dynamics',code,d['description'],m,basis,file,dyn=True,named=not iskr,tilt=True,rank=1)
        assert len(data)==252 and sum(r['tilt'] for r in self.rows)==249
        for src,n in [('japan',52),('supplements',23)]:
            file=T/f'refs/{src}_261229_2331.csv'
            records=read(file)
            assert len(records)==n
            for d in records:
                k=(d['shape'],float(d['length_mm']),float(d['width_mm']),float(d['thickness_mm']))
                assert self.by_key[k]==self.by_code[d['id']]
                self.link(k,src,d['id'],d['label'],float(d['mass_g']),'label' if src=='japan' else 'reported supplement',file,
                          source=d['source'],dyn=True,named=True,rank=20)

    def others(self):
        observed={}
        for file in sorted(P.glob('results/*/config*.json')):
            for c in configs(json.loads(file.read_text())):
                observed.setdefault(c['pill'],(c,file))
        assert len(observed)==20
        for code,(c,file) in observed.items():
            orig=code.split('_')[0];lowhigh=code!=orig
            basis='nominal mass held fixed' if lowhigh else 'label' if orig in ('far5','far10') else 'assumed or cross-market'
            self.link(dims(c),'product stress' if lowhigh else 'product',code,DATA[orig][0]+code[len(orig):].replace('_',' '),
                      c['mass'],basis,file,named=True,dyn=True,stress=lowhigh,rank=12 if lowhigh else 30)
        observed={}
        for file in sorted(S.glob('results/*/config*.json')):
            for c in configs(json.loads(file.read_text())):observed.setdefault(c['pill'],(c,file))
        assert len(observed)==4,observed.keys()
        for code,(c,file) in observed.items():
            self.link(dims(c),'primitive',code,'Shape study '+code,c['mass'],'assumed',file,dyn=True,named=True,rank=8)
        file=D/'input/fresh_261230_1114.json'
        base=json.loads(file.read_text())['configs']['G140-L04']
        for code,c in base.items():
            k=dims(c)
            assert self.by_key[k]==self.by_code['long' if code=='size00' else code]
            self.link(k,c['drum'],code,c['label'],c['mass'],'assumed' if code=='size00' else 'label' if code=='jp38' else 'reported supplement',file,dyn=True,named=True,current=True,rank=22)
        file=ROOT/'stairs_261231_0101/results/dimensions_261231_0110.csv'
        scales={'short':(.9,1.),'slim':(1.,.9),'both':(.9,.9)}
        codes=sorted({r['pill'] for r in read(file)})
        assert len(codes)==18
        for code in codes:
            original,mode=code.split('_')
            c=base[original];a,b=scales[mode];w=round(c['diameter']*b,7)
            self.link(('capsule',round(c['length']*a,7),w,w),'dimensional stress',code,code,c['mass'],'nominal mass held fixed',file,named=True,dyn=True,stress=True,rank=10)
        file=ROOT/'axial_study_261229_1825/checks/challenge_261229_1838.json'
        for d in json.loads(file.read_text()):
            l=d['length']
            self.link(('capsule',l,8.56,8.56),'axial check',f'axial{l}',f'Axial challenge {l:g} mm',.8,'nominal mass held fixed',file,dyn=True,named=True,stress=True,rank=7)
        file=ROOT/'end_feed_261229_1615/source/end_feed_261229_1615.py'
        for code,k in [('00',('capsule',23.4,8.56,8.56)),('000',('capsule',26.1,9.91,9.91)),('oval',('flat_oval',18.,9.4,8.4))]:
            self.link(k,'end feed','cad_'+code,'End feed '+code,proxy(*k),'box volume proxy',file,named=True,rank=5)

    def export(self):
        assert all(r['aliases'] and r['mass_g']>0 for r in self.rows)
        m=Counter(k for r in self.rows for k in ['dynamic','named','selected','tilt','current','stress','mass_conflict'] if r[k])
        print(len(self.rows),'unique,',m,len(self.links),'links',flush=True)
        assert m['current']==12
        with (HERE/f'bodies_{STAMP}.npz').open('xb') as f:
            np.savez(f,vertices=np.vstack(self.cloud),offsets=np.cumsum([0]+list(map(len,self.cloud))),
                     faces=np.vstack(self.faces),face_offsets=np.cumsum([0]+list(map(len,self.faces))))
        write('geometry',self.rows);write('crosswalk',self.links)

if __name__=='__main__':
    a=Atlas()
    a.archived();a.tilt();a.others();a.export()
    Catalog().write_case_index()


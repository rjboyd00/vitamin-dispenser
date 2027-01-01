"""Regenerate the two nominal escapement models and all 92 independent size draws."""
from build_catalog_261231_1613 import Atlas,ROOT,HERE,write as original_write
from catalog_261231_1610 import Catalog,EXT
import csv,json
import numpy as np

def write(name,rows):
    with (HERE/f'{name}_{EXT}.csv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def build():
    archive=ROOT/'independent_261230_0202'
    old=Catalog()
    a=Atlas()
    variants=[('long',23.3,8.53),('short',21.7,7.65)]
    for key,l,w in variants:
        a.link(('capsule',l,w,w),'escapement nominal','esc_'+key,'Escapement '+key,.75,'assumed',
               archive/'fork_261230_0202.py',named=True,rank=5)
    seen=set()
    for file in sorted(archive.glob('*cycles*.csv')):
        with file.open(newline='') as f:
            for r in csv.DictReader(f):
                seed=int(r['seed'])
                key,l,w=variants[int(r['mode'] in ('short','retuned'))]
                rng=np.random.default_rng(seed)
                lengths=rng.uniform(l-.4,l+.4,4)
                widths=rng.uniform(w-.15,w+.15,4)
                actual=np.r_[lengths,widths]
                stated=[float(r[f'{k}{n}']) for k in 'LD' for n in range(1,5)]
                assert np.array_equal(actual.round(3),stated),(file,seed)
                if (seed,key) in seen:continue
                seen.add((seed,key))
                for n,(length,width) in enumerate(zip(lengths,widths),1):
                    code=f'esc_{key}_{seed}_{n}'
                    a.link(('capsule',length,width,width),'escapement tolerance',code,
                           f'Escapement {key} seed {seed} piece {n}',.75,'assumed',file,dyn=True,stress=True)
    assert len(a.rows)==len(a.links)==94
    assert not set(r['vertex_sha256'] for r in a.rows) & set(r['vertex_sha256'] for r in old.rows)
    first_face=sum(row['n_faces'] for row in old.rows)
    for i,(q,src) in enumerate(zip(a.rows,a.links)):
        assert q['id']==src['id']==i
        q['id']=src['id']=len(old.rows)+i
        q['first_vertex']+=len(old._v)
        q['first_face']+=first_face
    with (HERE/f'escapement_{EXT}.npz').open('xb') as f:
        np.savez(f,vertices=np.vstack(a.cloud),faces=np.vstack(a.faces),
                 offsets=np.cumsum([0]+list(map(len,a.cloud))),face_offsets=np.cumsum([0]+list(map(len,a.faces))))
    write('escapement',a.rows)
    write('escapement_sources',a.links)
    extra=Catalog(extended=True)
    assert len(extra.rows)==12684 and len(extra.cases)==12717 and extra.cases[:len(old.cases)]==old.cases
    write('escapement_cases',[dict(case_id=c['case_id'],**src) for c,src in zip(extra.cases[len(old.cases):],a.links)])
    print('Added',len(a.rows),'entries from',len(seen),'distinct draws of four capsules and two nominal settings.')

if __name__=='__main__':build()


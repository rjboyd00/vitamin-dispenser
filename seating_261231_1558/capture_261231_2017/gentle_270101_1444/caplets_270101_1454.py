"""Whole-request check for nominal 11.9–12.1 mm caplets eligible for the original narrow drum."""
from coupling_270101_1447 import *
class Trim(Narrow):
    def hopper(self):
        super().hopper()
        for j in (0,1):
            el=ET.fromstring(self.assets[j])
            v=np.fromstring(el.attrib['vertex'],sep=' ').reshape(-1,3)
            x=abs(v[:,0]);inner=x<6.01
            assert inner.sum()==4 and np.allclose(x[inner],6.)
            edge=min(x[~inner]);assert edge>6.4
            f=.4/(edge-6.)
            v[inner,0]=np.sign(v[inner,0])*6.4
            y=abs(v[np.argmin(abs(x-edge)),1])
            v[inner,1]=np.sign(v[inner,1])*((1-f)*abs(v[inner,1])+f*y)
            v[inner&(v[:,2]>0),2]+=.4*.67
            el.set('vertex',' '.join(map(str,v.ravel())))
            self.assets[j]=ET.tostring(el,encoding='unicode')
def subset():
    with gzip.open(folder.parent/'clutch_270101_1243'/'sharing_270101_1255.csv.gz','rt')as f:
        return [int(r['row'])for r in csv.DictReader(f)if r['7962_10']in ('ellipsoid','hull')and r['shape']=='caplet' and abs(lib.cases[int(r['row'])]['length_mm']-12)<=.100001]
models12=subset()
assert 3347 in models12 and len(models12)==len(set(models12))
def full(job):
    rows=[]
    for cls,opening in [(Narrow,12.),(Trim,12.8)]:
        r,=try_all(job,[original],{job[0]:cls},382000000,guarded,partial(Monitor,face=ref))
        assert r['nominal_flat']
        rows.append(dict(**r,opening=opening,length=lib.cases[job[0]]['length_mm']))
    assert rows[0]['pose']==rows[1]['pose']
    return rows
if __name__=='__main__':
    print('models',len(models12))
    fine='fine'in sys.argv
    jobs=plans(models12,[0],31.25)if fine else plans(models12,range(3))
    np.random.default_rng(34321).shuffle(jobs)
    run_batch(jobs,folder/('capfine_270101_1454.csv.gz' if fine else 'caplets_270101_1454.csv.gz'),full,4 if fine else 6)

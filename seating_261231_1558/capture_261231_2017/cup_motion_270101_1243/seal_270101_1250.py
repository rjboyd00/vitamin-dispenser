"""Same underlying run with the exposed end of the moving 8 mm shaft and a low bed closure."""
from catches_270101_1245 import *
stub='<geom name="stub" type="cylinder" pos="0 -19.95 0" size="4 .75" euler="1.5707963268 0 0"/>'
web='<geom name="web" type="box" pos="0 -22.675 -3.5" size="16 1 1.5"/><geom name="cover" type="box" pos="0 -21.4375 -6" size="16 2.2375 1"/>'
def task(mode):
    s=Study(12717,'pile','shelf',62.5);tr=Trial(s,12717,'pile',1,62.5,1)
    if mode!='bare':
        i=s.xml.index('</body>',s.xml.index('name="drum"'));s.xml=s.xml[:i]+stub+s.xml[i:]
    if mode=='sealed':s.xml=s.xml.replace('</worldbody>',web+'</worldbody>')
    x,st,status,hit,code=observe(s,tr,'soft',variants)
    orig=np.load(D/'early_12717_270101_1249.npz')['x']
    assert np.array_equal(x[:550],orig[:550]) and not code
    q=x[:,-35:].reshape(-1,5,7)
    np.savez_compressed(D/f'{mode}_12717_270101_1250.npz',q=q[::2],hit=hit,vertices=s.vs[0])
    diff=np.where(np.any(orig[:min(len(x),len(orig))]!=x[:min(len(x),len(orig))],axis=1))[0]
    result=dict(arm=mode,pose=tr.meta['pose'],turn_s=status[3]/100,solver=code,exits=encode(hit[:,11]),impacts=encode(hit[:,6]),
        first_difference_ms=diff[0] if len(diff) else '',final4=','.join(map(str,q[-1,4,:3].round(3))),min_z4=round(q[:,4,2].min(),3),overlap=round(st[0],3))
    print(result,flush=True)
    return result
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool,open(D/'seal_270101_1250.csv','w') as out:
        rows=list(pool.map(task,['bare','shaft','sealed']));w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

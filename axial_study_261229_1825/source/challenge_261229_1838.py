"""Known states for testing double-feed detection and a missed seating condition."""
from retry_261229_1836 import Retry,case,ROOT,np,datetime,json,mj
def check():
    examples=[]
    for y_list,L,z,horizontal in [([0],23.4,17.62,True),([-5.8,5.8],11.,17.62,True),([0],16.,21.34,False)]:
        cfg=case('geometry',23.4,initial=0,shake=0.,length=L,settle=.10)
        quat=[2**-.5,2**-.5,0.,0.] if horizontal else [1.,0.,0.,0.]
        init=np.array([[0.,y,z,*quat] for y in y_list])
        s=Retry(cfg,0,init)
        mj.mj_forward(s.m,s.d)
        overlap=max(0.,-s.d.contact.dist.min(initial=0.))
        assert overlap<.01,overlap
        r=s.run(1)[0]
        examples.append(dict(length=L,n=len(y_list),oriented=horizontal,initial_overlap=overlap,
                             beam_count=r['last_beams'],status=r['status'],drops=r['drops']))
    assert examples[0]['drops']==1 and examples[1]['drops']==2 and examples[2]['status']=='unfilled'
    return examples
if __name__=='__main__':
    out=check()
    path=ROOT/'checks'/datetime.now().strftime('challenge_%y%m%d_%H%M.json')
    with path.open('x') as f:json.dump(out,f,indent=2)
    print(path,out)

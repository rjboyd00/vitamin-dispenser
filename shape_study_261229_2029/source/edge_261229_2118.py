"""Second pass for cylindrical tablets. Compare two upright orientations and a shallow relief."""
from checked_261229_2032 import run,design,CheckedTrial,mj,np,ROOT,datetime,json,math
def profiles():
    base=design('disc','rails')
    coin=dict(base,name='coin',span=7.65,lane=8.10,flat=False,seat=10.38,r=6.1,flare_z=18.75,flare=1.1,
        left=[[-7,0],[-7,23],[-16,37],[-21.5,52]],right=[[7,0],[7,23],[16,37],[21.5,52]])
    ledge=dict(coin,name='coin_ledge',left=[[-9,0],[-9,22],[-19,31],[-21.5,52]],
               right=[[6.55,0],[6.55,31.5],[-3,36],[-3,38.5],[17,52]])
    transverse=dict(base,name='edge',span=12.6,lane=13.,flat=True,seat=10.35,r=3.85,flare_z=19.,flare=1.,
                    left=[[-4.15,0],[-4.15,25],[-17,38],[-21.5,52]],
                    right=[[4.15,0],[4.15,25],[17,38],[21.5,52]])
    relief=dict(base,name='relief',seat=14.65,r=6.48,span=13.1,lane=13.5,flare_z=19.3,flare=1.15,
                left=[[-9,0],[-9,22.4],[-19,31],[-21.5,52]],
                right=[[7.3,0],[7.3,32],[-3,37],[-3,39],[18,52]])
    return [base,coin,ledge,transverse,relief]
def controls():
    rows=[]
    for c in profiles():
        face='Z'
        if c['name'].startswith('coin'):face='Y'
        if c['name']=='edge':face='X'
        quat={'X':[2**-.5,0.,2**-.5,0.],'Y':[2**-.5,2**-.5,0.,0.],'Z':[1.,0.,0.,0.]}[face]
        h=c['length']/2 if face=='Z' else c['diameter']/2
        init=np.array([[0.,0.,c['seat']+h+.1,*quat]])
        t=CheckedTrial(dict(c,ccd=150,initial=0.,shake=0.),init,0)
        row=t.run(1)[0]
        rows.append(dict(design=c['name'],start_normal=face,initial_overlap_mm=row['initial_overlap_mm'],
                         exits=row['drops'],status=row['status'],pinch_ms=row['pinch_ms']))
    print(rows,flush=True)
    path=ROOT/'checks'/datetime.now().strftime('edge_controls_%y%m%d_%H%M.json')
    with path.open('x') as f:json.dump(rows,f,indent=2)
    assert all(x['status']=='complete' and x['exits']==1 and not x['initial_overlap_mm'] for x in rows)
if __name__=='__main__':
    controls()
    run([profiles()],range(1501,1513),1,'edge',4)

from across_270101_1509 import *
from gate_270101_1511 import CurtainCheck
src=(OUT/'shadow_270101_1505.py').read_text().split("if __name__")[0]
src=src.replace('for h,z in enumerate(ROWS):','xyz=xyz[:,:,[1,0,2]]\n        for h,z in enumerate(ROWS):')
ns={'__file__':str(OUT/'shadow_270101_1505.py')}
exec(compile(src,'shadow','exec'),ns)
ev=pd.read_csv(OUT/'extra_270101_1512.csv')
rows=[]
with np.load(OUT/'extra_270101_1512.npz')as d:
    for e in ev.itertuples(index=False):
        row,a=ns['make'](e,d);k=str(e.event)
        sn,start,z=next(profiles(e,a[k+'index'],a[k+'spans']))
        assert sn=='across9' and row['bodies_visible']==2
        frames=np.full(e.frames,511)
        frames[start:start+len(z)]^=z[:,0]
        for ph in range(2):
            gate=CurtainCheck();gate.arm(0,511)
            for tick,lit in enumerate(frames[ph::2].tolist()):gate.read(tick,lit,tick==20*e.turn)
            answer=gate.finish(True,0,511)
            occ=np.flatnonzero(frames[ph::2]!=511)
            rows.append(dict(case=e.case,rep=e.rep,seed=e.seed,full_span_ms=row['full_span_ms'],full_runs=row['full_runs'],
                 phase=ph/4,span_ms=(occ[-1]-occ[0]+1)*.5,observed_runs=1+sum(np.diff(occ)>1),gate=answer))
q=pd.DataFrame(rows)
print(q.to_string(index=False))
q.to_csv(OUT/'verify_270101_1513.csv',mode='x',index=False)

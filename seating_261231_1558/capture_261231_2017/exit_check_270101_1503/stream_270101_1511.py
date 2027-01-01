"""Drive the pure Python gate with complete quiet frames before and after each release."""
from across_270101_1509 import OUT,profiles,np,pd
from gate_270101_1511 import CurtainCheck
events=pd.read_csv(OUT/'events_270101_1507.csv.gz')
check=pd.read_csv(OUT/'across_phase_270101_1509.csv.gz').query('ms==.5 and scenario=="across9"').set_index(['event','phase_ms'])
rows=[]
with np.load(OUT/'across_270101_1509.npz')as d:
    for e in events.itertuples(index=False):
        k=str(e.event)
        sn,start,z=next(profiles(e,d[k+'index'],d[k+'spans']))
        assert sn=='across9'
        frames=np.full(e.frames,511)
        frames[start:start+len(z)]^=z[:,0]
        for ph in range(2):
            gate=CurtainCheck();gate.arm(0,511)
            for tick,lit in enumerate(frames[ph::2].tolist()):
                gate.read(tick,lit,tick==20*e.turn)
            answer=gate.finish(True,0,511)
            assert (answer=='optical candidate')==check.loc[(e.event,ph/4),'top_timed'],(e.event,ph,answer)
            rows.append(dict(event=e.event,ms=ph/4,group=e.group,lower=e.lower,result=answer))
out=pd.DataFrame(rows)
print(pd.crosstab(out.group,out.result).to_string())
out.to_csv(OUT/'stream_270101_1511.csv',index=False,mode='x')
for fault in ['missing_frame','off_failure','on_failure','isolation','early','lost','second_edge','post_test','repeat_finish']:
    gate=CurtainCheck();gate.arm(int(fault=='off_failure'),510 if fault=='on_failure'else 511)
    for j in range(2001):
        if j==20 and fault=='missing_frame':continue
        sample=509 if 1450<=j<1470 or j==42 and fault=='early'else 511
        gate.read(j,sample,j==50 or (j==1200 and fault=='second_edge'),j!=30 or fault!='lost')
    if fault=='repeat_finish':assert gate.finish(True,0,511)=='optical candidate'
    assert gate.finish(fault!='isolation',0,510 if fault=='post_test'else 511)!='optical candidate',fault

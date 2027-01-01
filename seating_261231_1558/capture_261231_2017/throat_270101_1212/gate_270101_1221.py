"""Retrospective interlock check. Match original outcomes before extracting new diagnostics."""
from check_270101_1217 import *
def inspect_row(r):
    log.rows=[]
    s=Study(int(r['case']),r['load'],r['arm'],float(r['us']))
    code,t,st=s.motion(int(r['seed']),r['load'])
    outcome=decode(score(s,code,t,st))
    assert all(str(outcome[k])==r[k] for k in ('outcome','exit_mask','solver_code','max_overlap_mm','gate_closed','success'))
    out={k:r[k] for k in 'arm case rep us seed load outcome stall one double held gate_closed success worst_s'.split()}
    rec=dict(gap158='',gap159='',gap160='',nearest='',tilt='',highest='',lowest='',above='',intersects='',closed_3='',robust_close='',possible_close='')
    if outcome['outcome']=='numerical':return [dict(**out,**rec)]
    q=s.model.joint('gl').qposadr[0]
    gaps=10.1-2*t[158:161,q]
    assert abs(gaps[-1]-float(r['gap_160']))<=.00051
    assert (gaps[-1]<3.5)==outcome['gate_closed']
    rec.update(gap158=gaps[0],gap159=gaps[1],gap160=gaps[2],closed_3=max(gaps)<3.5,
               robust_close=max(gaps)+.10<3.5,possible_close=max(gaps)-.10<3.5)
    interacting=[]
    for j,p in enumerate(t[160,-7*s.n:].reshape(-1,7)):
        mat=rotation(p[3:])
        v=s.vs[j]@mat.T+p[:3]
        a,b=v.min(0),v.max(0)
        if a[1]<s.face and b[1]>-12.375 and a[2]<22 and a[0]<4.8 and b[0]>-4.8:
            tilt=math.degrees(math.acos(min(1,abs(mat[2,1]))))
            interacting.append((a[2],b[2],j,tilt))
    if interacting:
        low,high,i,tilt=min(interacting)
        rec.update(nearest=i,lowest=low,highest=high,tilt=tilt,above=high-22,intersects=len(interacting))
    return [dict(**out,**rec)]
if __name__=='__main__':
    cases=[]
    for p in sorted(home.glob('check_*_270101_1217.csv.gz')):
        with gzip.open(p,'rt')as f:cases.extend(r for r in csv.DictReader(f) if r['arm'] in ('spacer','shelf'))
    assert len(cases)==320
    batch(cases,'gate_270101_1221.csv.gz',inspect_row,6)

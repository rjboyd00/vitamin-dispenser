"""Equal-mass collision, replay identity, and known kinematic limits."""
from calibration_261230_1114 import *
from evaluate_261230_1117 import read,load
from confirmation_261230_1114 import fresh

def collision(s,u,vel,shift):
    # Two isolated endcaps closing head-on at 0.4 m/s. No gravity.
    loc=CONFIG['length']/2
    body=text([0,0,-loc,0,0,u,0,0,vel+shift,0,0,0])
    body+=text([0,0,loc,0,0,1,0,0,-vel+shift,0,0,0])
    d=invoke(s.header(CONFIG,2,mode=1)+body+text([0])+text([0,0,0,.005]))
    return (shift-float(d[-1]['vz']))/vel
def check_pair():
    lines=[]
    for us in (50,25,12.5,5):
        for e in (.40,.65,.90):
            for k in (4000,8000,16000):
                s=Setting(us=us,k=k,rebound=e)
                a=collision(s,1,200.,0.)
                b=collision(s,-1,200.,150.)
                assert abs(a-b)<1e-7 and 0<a<1
                if us==5:assert abs(a-e)<.006
                lines.append(dict(us=us,k=k,target=e,normal=a,axis_reversed_moving=b))
    return lines
def check_limits():
    d=read('calibration')+read('targets')
    for test in ['rolling','slide','impact']:
        selected=[r for r in d if r['test']==test and (test!='impact' or r['angle_deg']=='90')]
        print(test,'end-on only' if test=='impact' else '',len(selected),'max abs error',max(abs(float(r['error'])) for r in selected))
        for r in selected:
            if test!='impact':assert abs(float(r['error']))<1e-5
            elif float(r['us'])<=5:assert abs(float(r['error']))<.003
    reference=load('input','initial_contact','csv')
    control=[r for r in read('properties') if r['case']=='immediate' and r['turn']=='1']
    assert len(control)==12
    for row in control:
        ref,=[r for r in reference if all(r[k]==row[k] for k in ['pill','seed','design'])]
        assert abs(float(ref['smooth_mm'])-float(row['initial_mm']))<1e-6
    print('Initial smooth interference matches for all 12 starts')
def repeat():
    data=read('confirmation')
    for pk in fresh()[:2]:
        for us in [25,12.5]:
            k='G140-L04'
            before=[v for v in data if v['design']==k and v['pill']==pk['pill'] and int(v['seed'])==pk['seed'] and float(v['us'])==us]
            after=run((k,pk,'fresh',Setting(us=us)))
            assert before==[{key:str(value) for key,value in record.items()} for record in after]
    print('Four fresh starts reproduced exactly')
if __name__=='__main__':
    checks=check_pair()
    check_limits()
    repeat()
    with (ROOT/'analysis'/f'pair_checks_{stamp()}.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=checks[0]);w.writeheader();w.writerows(checks)
    print(len(checks),'isolated collision comparisons passed')

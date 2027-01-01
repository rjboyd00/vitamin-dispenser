"""Matched pulse and offset trials. All shortlists use old layouts exclusively."""
from matrix_261231_1436 import *
from score_261230_1442 import paired
from statistics import mean
TUNE_ORIGINAL=[Pulse(False,False,d,a,t).code for d,a,t in product((1,2,4),(45,80,100),(1,2,4))]
TUNE_STAGGER=[saw(5,.5,Pulse(True,True,d,a,t),115) for d,a,t in product((1,2,4),(45,80,100),(1,2,4))]
START=saw(5,.5,beta=115)
def rate(data):
    return sorted(summaryflow(data),key=lambda r:(-r['passed'],-r['strict'],-r['metered'],r['stop'],r['press'],-r['clean'],r['design']))
def winner(data,names):
    q=rate([r for r in data if r['design'] in names])
    assert len(q)==len(names)
    return q[0]['design']
def shortlist():
    a,b=runs('pulse'),runs('offset')
    assert len(a)==324 and len(b)==120
    arr=[START,winner(a,set(TUNE_ORIGINAL)-{SLIM}),winner(a,set(TUNE_STAGGER)-{START}),
         winner(b,[v for v in PITCHES if v!=START and cases[v].stagger])]
    return list(dict.fromkeys(arr))
def chosen():
    confirm=runs('rerank')
    assert len(confirm)==48*len(shortlist())
    return winner(confirm,shortlist())
def nominees():
    # Compare the two drive schemes at fixed tooth pattern, plus the new setting.
    return list(dict.fromkeys([SLIM,PHASE[-1],START,chosen(),SIDE,NARROW,WIDE]))
if __name__=='__main__':
    if 'pulse' in sys.argv:execute('pulse',TUNE_ORIGINAL+TUNE_STAGGER,SAMPLE,us=25)
    if 'rerank' in sys.argv:
        names=shortlist()
        print('Prior 48',names,flush=True)
        execute('rerank',names,VALID)
    if 'fresh' in sys.argv:
        names=nominees()
        print('Unseen',names,flush=True)
        execute('fresh',names,HOLD)
    if 'sensitivity' in sys.argv:
        arms=list(dict.fromkeys([SLIM,chosen(),PHASE[-1],SIDE]))
        execute('micro',arms,HOLD[:12],us=5)
        execute('soft',arms,HOLD[:12],law=ALT)

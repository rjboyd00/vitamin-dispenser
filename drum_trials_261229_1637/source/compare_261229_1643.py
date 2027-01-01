from run_261229_1643 import *
from rounds_261229_1642 import roof

if __name__=='__main__':
    vr=variants()
    tr=[vr['original'],vr['roof'],roof('steer',-3,34,29,-14,-1,wide=6.4),roof('incline',-1.5,33,28,-16,-1,wide=7.4)]
    cases=[dict(c,initial=-65,name=c['name']+'c',dwell=.08) for c in tr]
    for ix,val in enumerate([1.6,2.8]):
        for c in tr[1:]:
            cases.append(dict(c,initial=-65,name=c['name']+'v'+str(ix),dwell=.08,shake=val))
    batch(cases,list(range(1,13)),3,'agitation',8)

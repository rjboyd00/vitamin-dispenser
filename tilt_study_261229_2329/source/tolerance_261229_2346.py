"""Matched sensitivity trials on shortlisted, level drums."""
from shortlist_261229_2345 import *
def series_changes():
    groups=[]
    for (nominal,_),seeds,turns in series():
        k=nominal['drum']
        cases=[dict(nominal,name=f'{k}.still.0',shake=0.),
               dict(nominal,name=f'{k}.end.0',offset_y=.4)]
        groups.append((cases,seeds,turns))
    return groups
if __name__=='__main__':
    run('tolerance',series_changes(),7)

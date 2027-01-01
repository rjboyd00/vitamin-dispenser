"""Repeat the regression panel for the smallest successful lateral setback."""
from lip_270101_1315 import *
if __name__=='__main__':
    arms['back02']=(.2,.2,0)
    rows={q['seed']:q for q in archived()}
    baseline=[r for r in csv.DictReader(open(ROOT/'comparison_270101_1316.csv')) if r['variant']=='stock']
    run([(rows[r['seed']],float(r['us']),'back02') for r in baseline],'narrow_270101_1318.csv')

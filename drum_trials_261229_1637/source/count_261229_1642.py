from pathlib import Path
from collections import defaultdict
import csv,sys
def overview(folder):
    groups=defaultdict(list)
    for row in csv.DictReader(next(folder.glob("cycles*.csv")).open()):
        groups[row['variant']].append(row)
    print(folder)
    print("variant starts tries clean1 stalls timeout 0 2+ dryseeds pinch(.25,.5,1) minstock maxstock peak_mm mean1st1 seats")
    for v,g in groups.items():
        def seeds(f):
            return len({r['seed'] for r in g if f(r)})
        def count(f):
            return sum(bool(f(r)) for r in g)
        def over(n):
            return count(lambda r:float(r['pinch'+str(n)+'_ms'])>=10)
        def tally(n):
            return count(lambda r:r['status']=='complete' and int(r['drops'])==n)
        print(v,seeds(lambda r:1),len(g),tally(1),count(lambda r:r['status']=='stall'),count(lambda r:r['status']=='timeout'),tally(0),count(lambda r:int(r['drops'])>=2),seeds(lambda r:int(r['empty_streak'])>=2),over(25),over(50),over(100),min(r['start_count'] for r in g),max(r['start_count'] for r in g),max(float(r['max_intrusion_mm']) for r in g),count(lambda r:r['cycle']=='1' and r['drops']=='1'),count(lambda r:float(r['low_axis_deg'])<=6 and float(r['low_z'])<=19))
if __name__=='__main__':
    for f in sys.argv[1:]:overview(Path(f))

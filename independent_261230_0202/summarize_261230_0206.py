import csv,itertools,glob
from pathlib import Path
import xml.etree.ElementTree as ET
ET.parse('sequence_261230_0205.svg')
for file in ['cycles_261230_0203.csv','cycles_261230_0205.csv','cycles_261230_0206.csv','agitate_cycles_261230_0206.csv']:
    for mode,rs in itertools.groupby(csv.DictReader(open(file)),lambda r:r['mode']):
        rs=list(rs)
        print(file,mode, ' '.join(''.join(r['exits'] for r in rs[i:i+3]) for i in range(0,len(rs),3)), 'exits/block/precontact',*[sum(int(r[k]) for r in rs) for k in ['exits','blocked','early_contact']],'max overlap/step/warnings/lag',*[max(float(r[k]) for r in rs) for k in ['penetration_mm','step_mm','warnings','turn_lag']])

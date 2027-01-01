"""Selected on strict pass count after screening, before observing any new pack outcomes."""
from qualify_261231_0021 import *
PRIMARY='twelve_neat'
STANDARD='old_stock'
RAPID='quick_stock'
LOW=variant('slow_neat',BASELINE,REG[PRIMARY])
CHECK=json.loads((ROOT/'input/validation_261231_0017.json').read_text())['packs']
assert len(CHECK)==48 and not {p['signature'] for p in CHECK}&{p['signature'] for p in TEST+ARCHIVE}
ARMS_CHECK=[(STANDARD,OFF),(RAPID,OFF),(LOW,OFF),(PRIMARY,OFF),(STANDARD,SHAKE),(PRIMARY,SHAKE)]
REPEAT=[(RAPID,OFF),(PRIMARY,OFF),(STANDARD,SHAKE),(STANDARD,OFF)]
MATERIAL=[(PRIMARY,'all_smooth_quiet'),(RAPID,'all_smooth_quiet')]
def tasks(arms,us):
    return [(name,p,law,us,5) for p in CHECK for name,law in arms]
if __name__=='__main__':
    batch('confirm',tasks(ARMS_CHECK,12.5),workers=14)
    batch('refine',tasks(REPEAT,5),workers=14)
    batch('surface',tasks(MATERIAL,12.5),workers=14)

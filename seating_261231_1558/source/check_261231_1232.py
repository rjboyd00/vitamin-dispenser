"""Fixed choice before reading any results on reserve layouts. All comparisons use eight commands."""
from throat_261231_1231 import *
engine.BIN=ROOT/'build/validate_261231_1232'
def rebuild():
    engine.BIN.parent.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/validation_261231_1232.cpp'),'-o',str(engine.BIN)],check=True)
FIX=add('still13',Shelf('vee',13.5,moving=0))
FULL=add('full13',Shelf('vee',13.5,moving=1))
CAM=pulse('vee',13.5,.8,16)
SENSE='vee13.5_low2_r80_z45'
TAPERED=neck(SENSE)
NARROW='vee12_low2_r80_z45_cone'
CONTROL=[CAND,BARE,FIX,FULL,CAM,SENSE,TAPERED,NARROW]
RESERVE=json.loads((ROOT/'input/reserve_261231_1226.json').read_text())['packs']
VALID=[p for p in RESERVE if p['seed']<=155508]
SENS1=[p for p in RESERVE if p['seed']<=155502]
assert len(VALID)==48 and len(SENS1)==12 and not ({p['signature'] for p in RESERVE}&{p['signature'] for p in NEW+OLDER+LARGE})
if __name__=='__main__':
    rebuild();checklist(CONTROL)
    batch('held',jobs(CONTROL,VALID,OFF,12.5,8),workers=13)
    variants=[BARE,CAM,SENSE,NARROW]
    batch('fine',jobs(variants,SENS1,OFF,5,8),workers=13)
    batch('softer',jobs(variants,SENS1,ALT,12.5,8),workers=13)

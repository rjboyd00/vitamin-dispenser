"""Five commands from previously unused bottle configurations. No retries after a stop."""
from compare_261230_1443 import *
NEW=json.loads((ROOT/'input/extended_261230_1443.json').read_text())['packs']
def finalists():
    arms=choices()
    return {**{key:arms[key] for key in ('reference','drum_smooth','drum_damped','drum_elastic')},
            'all_smooth':setting(ALL,FACE),'low23':setting(ALL,(.4,.23,8000,.008))}
if __name__=='__main__':
    assert len(NEW)==96 and len({p['signature'] for p in PACKS+NEW})==288
    batch('extended',trials(finalists(),NEW,[12.5],5),workers=8)

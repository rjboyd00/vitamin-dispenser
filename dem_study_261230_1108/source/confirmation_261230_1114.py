"""Freeze both candidates, three solver resolutions, and the same 192 new starts before scoring."""
from model_261230_1112 import *
def fresh():
    d=json.loads(next((ROOT/'input').glob('fresh_*.json')).read_text())
    for design,group in d['configs'].items():
        for name,c in group.items():
            if name in DATA['configs'][design]: assert c==DATA['configs'][design][name]
            DATA['configs'][design][name]=c
    return d['packs']
if __name__=='__main__':
    packs=fresh()
    batch('confirmation',[(k,p,'fresh',Setting(us=u)) for u in [50,25,12.5] for k in ['G140-L04','G140'] for p in packs],workers=10)

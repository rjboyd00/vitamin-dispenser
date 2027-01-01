"""Fixed comparison set selected after the loading screen. Seeds 601 through 664."""
from axial_261229_1826 import ROOT,batch,json

def configs():
    doc=json.loads(next((ROOT/'results/screen_261229_1827').glob('config*.json')).read_text())
    byname={c['name']:c for c in doc['configs']}
    return [byname[k] for k in ('full_fixed','full_sync','mid_fixed','mid_zero','mid_sync','mid_late','short_fixed','short_late')]

if __name__=='__main__':
    batch(configs(),list(range(601,665)),5,'holdout',10)

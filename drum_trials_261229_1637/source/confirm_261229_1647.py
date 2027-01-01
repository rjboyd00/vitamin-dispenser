"""Matched full-bottle experiment. Configurations chosen before these new packings."""
from testbench_261229_1644 import *
def profile(folder,tag):
    file=next((ROOT/'results'/folder).glob('config_*.json'))
    return next(v for v in json.loads(file.read_text())['configs'] if v['name']==tag)

def chosen():
    elbow=profile('refined_261229_1646','elbow_arm')
    powered=profile('motion_261229_1646','slant_y')
    still=dict(powered,shake=0,name='slant_still')
    return [BASE,elbow,still,powered]

if __name__=='__main__':
    batch(chosen(),list(range(101,141)),5,'holdout',8)

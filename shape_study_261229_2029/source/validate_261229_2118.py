"""Screen picks by clean count. The flat tablet tie uses the original shelf with rails."""
from checked_261229_2032 import design,run
PAIRS=dict(long='offset',short='rails',oval='pocket',disc='rails')
def selections():
    return [[design(pill,arm) for arm in ['reference',candidate]] for pill,candidate in PAIRS.items()]
if __name__=='__main__':
    run(selections(),range(1301,1317),2,'validation',7)

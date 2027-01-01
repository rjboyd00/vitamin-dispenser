"""Test whether the full-surface benefit persists on a finer grid."""
from sensitivity_261230_1446 import *
def faces():
    return {k:finalists()[k] for k in ('all_smooth','low23')}
if __name__=='__main__':
    batch('faces',trials(faces(),SUBSET[:48],[25,5]),workers=4)

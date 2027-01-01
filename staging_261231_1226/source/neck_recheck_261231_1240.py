"""Post hoc repeat of the 12 mm demand design with the alternative taper on all 24 additional piles."""
from passive_261231_1236 import *
if __name__=='__main__':
    batch('latecone',jobs([NARROW],RETEST,OFF,12.5,8),workers=10)

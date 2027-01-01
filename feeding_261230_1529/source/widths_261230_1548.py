"""Additional 48 piles not used in the initial V panel plus the locked +1.5 mm geometry on all 72."""
from feed_261230_1530 import *
WIDTHS=['vslow3','vslow8','vslow15']
if __name__=='__main__':
    batch('widths',jobs(WIDTHS,TEST[24:],us=12.5,n=5),workers=13)
    batch('fixed',jobs(['fixed_flush15'],TEST,us=12.5,n=5),workers=13)

from feed_261230_1530 import *
from channel_261230_1533 import cases
ARMS=list(cases)[list(cases).index('free15'):list(cases).index('side_still')+1]
if __name__=='__main__':batch('second',jobs(ARMS,SCREEN),13)

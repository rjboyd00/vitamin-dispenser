from feed_261230_1530 import *
from channel_261230_1533 import cases
ARMS=[name for name in list(cases)[:list(cases).index("free15")] if name not in ['recover','lift_late','gap55']]
if __name__=='__main__':batch('screen',jobs(ARMS,SCREEN),12)

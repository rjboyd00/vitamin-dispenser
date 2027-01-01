from feed_261230_1530 import *
from channel_261230_1533 import cases
ARMS=['mm12','mm28','mm44','mm60','mm72','locked','bare','reverse','high','moderate','up_only','rake']
if __name__=='__main__':batch('spacing',jobs(ARMS,ARCHIVE[24:60],us=25,n=3),workers=8)

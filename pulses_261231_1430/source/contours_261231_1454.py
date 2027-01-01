"""Secondary comparison after the isolated trial. Same five-tooth height, offset, and drive."""
from profiles_261231_1446 import *
CURVES=[Saw(profile=p).tag for p in ['crown','late']]
if __name__=='__main__':
    execute('curves',CURVES,MATCHED,workers=5)

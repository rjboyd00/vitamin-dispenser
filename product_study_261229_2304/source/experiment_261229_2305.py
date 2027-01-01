from batch_261229_2305 import run,model,DATA,MODES
import sys
if __name__=='__main__':
    options=[[model(p,m) for m in MODES] for p in DATA]
    if sys.argv[1]=='screen':run(options,range(2201,2211),1,'screen',9)
    if sys.argv[1]=='demo':run(options,[2201],1,'demo',5,True)

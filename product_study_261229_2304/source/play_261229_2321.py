"""Bracket total end clearance at fixed offsets. The cover pair stays centered."""
from closed_261229_2317 import run,group,sealed

def options():
    out=[]
    for p,k in [('far5','covers9'),('adderall','dedicated')]:
        center=next(c for c in group(p) if c['name']==k)
        out.append([dict(center,name=tag,offset_y=y) for tag,y in [('front',-.4),('rear',.4)]])
    return sealed(out)

if __name__=='__main__':run(options(),range(2801,2811),2,'closedplay',6)

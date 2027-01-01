"""Retain actual positions, events, and independent clocks for the two example cases."""
from pathlib import Path
import sys,gzip,json
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'tipping_270101_1132'))
import render_270101_1142 as renderer
from film_270101_1147 import *
from PIL import ImageOps
with gzip.open(folder/'stock_270101_1207.json.gz','rt')as f:stock=json.load(f)
current=read(pl[133]);assert current['through']==1 and current['confirmed']==1
def previous(g):
    return {2:'1facac',3:'ff8050',4:'187e87',5:'7972ba',6:'574c9f',0:'91abba'}.get(g['b'],'ffc244')
renderer.style=previous
drum=View(stock,az=33,el=20,center=(0,-22,9),span=169)
end=View(stock,az=89.9,el=2,center=(0,0,1),span=79)
renderer.style=style
now=View(current,az=14,el=32,center=(0,-9,18),span=171)
close=View(current,az=10,el=25,center=(0,33,5),span=61)
def title(x,y,t,c):text(pen,x,y,t,20,c,True)
B=Image.new('RGB',(1440,880),'#f9f8f4')
pen=ImageDraw.Draw(B)
title(40,38,'OPEN VITAMIN DISPENSER     /     MECHANISM CHANGE',teal)
text(pen,1400,38,'SAME 9 mm ROUND MODEL     /     DIFFERENT STARTS',17,dim,True,'rm')
for x,tag,t,detail in [(40,'EARLIER','Rotating drum','A cavity in the cylinder carries the load through half a turn.'),(736,'CURRENT','Sliding floor','The pocket stays in place. A blade closes before the floor opens.')]:
    text(pen,x,96,tag,18,teal,True)
    text(pen,x,138,t,36,ink,True)
    text(pen,x,182,detail,20,ink)
    pen.rectangle((x,216,x+663,749),fill=bgcolor)
pen.rectangle((0,784,1440,880),fill=ink)
text(pen,42,816,'Simulated cutaways   /   Five tablets per feed   /   Model 2074   /   Housing and near walls hidden',21,'white',True)
text(pen,42,852,'Selected requests with separate clocks and solver steps. These two clips cannot establish comparative reliability.',19,'#c7e0e6')
def show(p,q=1):
    im=B.copy();d=ImageDraw.Draw(im)
    a=round((.65+1.96*p)*200)*5
    b=round((.69+1.31*p)*200)*5
    for x,v,v2,ms,label,detail in [(40,drum,end,a,'Along the shaft','250 µs step'),(736,now,close,b,'Gate and floor','125 µs step')]:
        composite(im,v.frame(ms,664,321,q,10),x,216,3)
        tile=v2.frame(ms,286,206,q,8)
        im.paste('#e2ebee',(x,541,x+664,750))
        composite(im,tile,x+5,543,0)
        text(d,x+316,589,label,23,ink,True)
        text(d,x+316,628,f'{ms/1000:.3f} s   •   '+detail,17,dim)
        if x==40:
            n=sum(0<t<=ms/1000 for t in stock['cross'])
            m='4 exits in 23 ms' if n==4 else ('Turning' if ms>1600 else 'Loading')
            if n and n<4:m=f'{n} crossed'
        else:
            m='Loading' if ms<current['trigger'] else ('Isolating' if ms<current['trigger']+360 else ('Opening' if ms<current['trigger']+660 else '1 confirmed exit'))
        text(d,x+316,685,m,23,teal if x==736 else '#a34222',True)
    return im
if __name__=='__main__':
    if 'test' in sys.argv:show(.48,2).save(folder/'cutaway_270101_1208.png')
    else:
        proc=raw(folder/'then_and_now_270101_1207.mp4',1440,880,24,17)
        try:
            for k in range(250):
                proc.stdin.write(show(min(1,k/213),2).tobytes())
        finally:
            proc.stdin.close()
            assert proc.wait()==0


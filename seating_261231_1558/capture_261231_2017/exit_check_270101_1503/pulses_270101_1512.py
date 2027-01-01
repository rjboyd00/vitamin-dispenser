"""Show simulated exposures sampled at 0.25 ms. Row ticks count ideal center-ray interruptions."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent
q=pd.read_csv(P/'events_270101_1507.csv.gz')
s=np.load(P/'across_270101_1509.npz')
im=Image.new('RGB',(1500,868),'#F4F7F8')
d=ImageDraw.Draw(im)
ink='#132F47';muted='#486376';green='#147970';red='#B03E36';blue='#346CA5'
def text(x,y,msg,px=22,color=ink,bold=False):
    path='/System/Library/Fonts/Supplemental/Arial'+(' Bold'if bold else '')+'.ttf'
    d.text((x,y),msg,fill=color,font=ImageFont.truetype(path,px),anchor='lm')
text(45,40,'Two caplets can cast one continuous shadow',40,ink,True)
text(45,90,'Simulated outlet at Z −32 mm   /   Each thin track represents one of nine light paths. The bar above shows any path blocked.',23,muted)
xo=450;scale=24
for j,(event,name)in enumerate([(7,'One caplet'),(0,'Two overlapping caplets'),(434,'One triangular tablet'),(1,'Two separated caplets')]):
    h=158+155*j;e=q.iloc[event];key=str(event)
    idx=s[key+'index'];a=s[key+'spans'][:,:,0,:]
    y=np.arange(-14,14.1,3.5)
    bits=((a[:,:,0,None]<=y)&(a[:,:,1,None]>=y)).any(axis=1)
    use=np.flatnonzero(bits.any(axis=1));t0=idx[use[0]]
    d.rounded_rectangle([25,h-22,1475,h+117],15,fill='white')
    text(44,h+10,name,24,ink,True)
    text(44,h+49,f'Model {e.case}   /   {e["shape"]}',21,muted)
    text(44,h+85,f'Full plane span   {e.full_span_ms:g} ms',20,muted)
    for b in range(9):
        yc=h+32+b*9;d.line([xo,yc,xo+40*scale,yc],fill='#DFE8EB',width=2)
    for k in use:
        x=xo+int((idx[k]-t0)*scale/4)
        d.rectangle([x,h,x+5,h+15],fill=blue if e.lower==1 else red)
        for b in np.flatnonzero(bits[k]):
            yc=h+32+b*9;d.rectangle([x,yc-3,x+5,yc+3],fill=green)
    xc=xo+int(19.5*scale);d.line([xc,h-16,xc,h+115],fill='#BA7910',width=3)
text(xo+19.5*scale-70,121,'19.5 ms limit',18,'#97590C',True)
for n in range(0,41,5):text(xo+scale*n-7,768,str(n),19,muted)
text(46,768,'Time from first blocked ray (ms)',21,ink,True)
text(45,825,'A long pulse triggers a hold. It cannot tell these two overlapping caplets from every valid single.',25,ink,True)
im.save(P/'pulses_270101_1512.png')

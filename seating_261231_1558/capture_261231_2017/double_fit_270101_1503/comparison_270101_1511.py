"""Dimensionally scaled projections along the pocket axis, using stored model vertices."""
from audit_270101_1508 import D,STAMP,F,lib
from twin_270101_1510 import surface
from PIL import Image,ImageFont, ImageDraw
from scipy.spatial import ConvexHull
import numpy as np
S=2
img=Image.new('RGB',(S*1500,S*790),'#f7f8f7')
p=ImageDraw.Draw(img)
ink='#172d3a'
def label(x,y,text,size=22,bold=False,color=ink,anchor='lt'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',S*size)
    p.text((S*x,S*y),text,font=font,fill=color,anchor=anchor)
label(50,38,'How two caplets fit under the cover',45,True)
label(52,104,'Axial projections of rigid meshes in the rotating pocket   /   All dimensions in millimeters',23)
pairs=np.load(D/'placements_270101_1508.npz')
def draw(j,heading,detail,foot,bodies,f=F,twin=False):
    cx=258+j*492
    def xy(x,z):return (S*(cx+x*45),S*(558-(z-15.6)*45))
    def poly(v,c):p.polygon([xy(*a) for a in v],fill=c)
    def path(v,c,w=2):p.line([xy(*a) for a in v],fill=c,width=S*w,joint='curve')
    label(cx,174,heading,27,True,anchor='mt')
    label(cx,212,detail,19,False,anchor='mt')
    x=np.linspace(-4.58,4.58,160)
    poly([(-4.58,22.90),(4.58,22.90),*zip(x[::-1],np.sqrt(22.4566**2-x[::-1]**2))],'#354d5b')
    label(cx,234,'Inner cover bound  R22.457',15,True,'white','mt')
    poly([(-4.58,15.55),(-4.58,21.28),(-3.385,21.28),(-3.385,f+(.65 if twin else 0)),(-1.5,f),
        (1.5,f),(3.385,f+(.65 if twin else 0)),(3.385,21.28),(4.58,21.28),(4.58,15.55)],'#9dabb1')
    for v,col in zip(bodies,('#00827b','#3765bb')):
        q=v[:,[0,2]];q=q[ConvexHull(q).vertices]
        poly(q,col)
        path(np.r_[q,q[:1]],'#172d3a',1)
    for k in range(0,len(x)-4,7):path([(u,22.)for u in x[k:k+5]],'#d7531b',3)
    label(cx,583,f'Shelf  Z{f:.3f}',21,True,anchor='mt')
    label(cx,620,foot,20,anchor='mt')
draw(0,'1984   /   Standing pair','10.3 long  ×  6.0 wide  ×  3.2 thick','0.192 to the cover',pairs['case1984_standing'])
draw(1,'8178   /   Flat stack','13.0 long  ×  6.0 wide  ×  3.1 thick','0.093 to the cover',pairs['case8178_stacked'])
x,t,y=lib.vertices(1984).astype(float).T
h=max(surface(x)-t)
draw(2,'1984   /   Raised cradle','0.65 rise on either side of a 3.0 flat','0.110 above the flat at rest',[np.c_[x,y,17.30+h+t]],17.30,True)
label(50,687,'Orange dashes mark the old Z22 box limit. The curved cover sits farther out.',23,True,'#a53b12')
label(50,734,'The two pair placements include 0.04 between bodies and 0.02 under them. These are geometric examples of possible fits.',21)
with (D/f'comparison_{STAMP}.png').open('xb')as f:img.resize((1500,790),Image.Resampling.LANCZOS).save(f,'PNG')

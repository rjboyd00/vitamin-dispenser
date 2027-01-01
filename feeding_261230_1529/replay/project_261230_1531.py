"""Orthographic cutaways for the feeder. Lengths and coordinates are in mm."""
from functools import lru_cache
from pathlib import Path
from math import sin,cos,sqrt,hypot,ceil,floor,pi
import json
import cv2
import numpy as np
from numba import njit
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
S=2
VWIDTH=790
SIDE_H=576
TOP_H=312
SCALE=8
Y0=-78.0
ZMAX=75.5
DARK='#102D3D'
TEXT='#244555'
AQUA='#1B7F77'
LINK='#486576'
COVER='#A2BDC8'
BG='#F6F9F9'
ORANGE='#C65720'
LIP='#ECB64E'
LEFT='#3D73CE'
RIGHT='#DA5B51'
GOLD=(255,186,60)
WHITE=(244,248,249)
MINT=(87,234,208)

@lru_cache(None)
def font(size,style='regular'):
    try:
        if style=='mono':return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',size)
        return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',size,index={'bold':0,'demi':2,'regular':5}[style])
    except OSError:
        fallback={'bold':'DejaVuSans-Bold','demi':'DejaVuSans-Bold','mono':'DejaVuSansMono','regular':'DejaVuSans'}
        return ImageFont.truetype(fallback[style]+'.ttf',size)

def label(d,xy,s,size,c=TEXT,style='regular',anchor='lm',limit=None):
    f=font(size,style)
    if limit is not None and f.getlength(s)>limit:raise ValueError((s,limit,f.getlength(s)))
    d.text(xy,s,fill=c,font=f,anchor=anchor)

@njit
def capsules(rgb,items,ids,focus,r,h):
    """Nearest ray intersection with two spheres and the finite cylinder."""
    nr,nc=rgb.shape[:2]
    depth=np.full((nr,nc),-1e5,dtype=np.float32)
    visible=np.full((nr,nc),-1,dtype=np.int16)
    for i in range(len(items)):
        x,y,z,ux,uy,uz=items[i]
        xlo=max(0,int(floor(x-abs(ux)*h-r)))
        xhi=min(nc,int(ceil(x+abs(ux)*h+r))+1)
        ylo=max(0,int(floor(y-abs(uy)*h-r)))
        yhi=min(nr,int(ceil(y+abs(uy)*h+r))+1)
        # Unit vector in the projected axial direction.
        s=hypot(ux,uy)
        ax=ux/s if s>1e-12 else 1.
        ay=uy/s if s>1e-12 else 0.
        tint=GOLD if ids[i]==focus else MINT if ids[i] in (6,7) else WHITE
        for j in range(ylo,yhi):
            for k in range(xlo,xhi):
                dx=k-x; dy=j-y
                t=dx*ax+dy*ay
                w=dy*ax-dx*ay
                disc=r*r-w*w
                if disc<=0:continue
                radial=sqrt(disc)
                along=(t+uz*radial)/s if s>1e-12 else (h+1 if uz>0 else -h-1)
                if along>h or along< -h:
                    along=h if along>0 else -h
                    cap=disc-(t-along*s)**2
                    if cap<=0:continue
                    dz=along*uz+sqrt(cap)
                else:dz=(uz*t+radial)/s
                front=z+dz
                if front<=depth[j,k]:continue
                depth[j,k]=front
                visible[j,k]=ids[i]
                nx=(dx-along*ux)/r
                ny=(dy-along*uy)/r
                nz=(dz-along*uz)/r
                lamp=max(0.,-.32*nx-.72*ny+.616*nz)
                spec=max(0.,-.186*nx-.392*ny+.9007*nz)**22
                shade=.565+.31*lamp+.136*nz
                for c in range(3):
                    rgb[j,k,c]=min(255.,tint[c]*shade+48*spec)
    # Contact shading over visible surfaces. Bodies above the cut plane are hidden.
    for j in range(4*S,nr-4*S):
        for k in range(4*S,nc-4*S):
            if visible[j,k]==-1:continue
            f=1.
            for d in (S,4*S):
                n=0
                for a,b in ((0,d),(0,-d),(d,0),(-d,0)):
                    if depth[j+a,k+b]>depth[j,k]+d*1.3:n+=1
                f-=n*(.083 if d==S else .038)
            if f<1.:
                for c in range(3):rgb[j,k,c]*=max(.54,f)
    return visible

def hull2d(vertices):
    return cv2.convexHull(np.ascontiguousarray(vertices,np.float32)).reshape(-1,2)

class View:
    """Side cut through the bed and top view through the cover."""
    def __init__(self,meta,top=False):
        self.c=meta['config']
        self.top=top
        self.w=VWIDTH*S
        self.h=(TOP_H if top else SIDE_H)*S
        self.s=SCALE*S
        self.lip=-self.c['lane']*.5
        self.parts=[]
        self.movers=[]
        self.r=.5*self.c['diameter']
        self.half=.5*self.c['length']-self.r
        # Side view looks down -x. Top view looks down -z.
        self.R=np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,1.]]) if top else np.array([[0.,1.,0.],[0.,0.,-1.],[1.,0.,0.]])
        self.origin=np.array([-Y0*self.s,self.h*.5 if top else ZMAX*self.s,0.])
        self.bed=[]
        self.roofs=[]
        for p in meta['solids']:
            role=p['role']
            v=np.array(p['vertices'])
            if p.get('rotor',0) or p['id']<=53 or role.startswith('bore_') or role=='catch_floor':continue
            # A solid's side projection is its convex silhouette. Omit side walls in that view.
            mobile=p.get('move',0)
            cut=v
            if role=='finger' and not top:
                cut=v[np.isclose(abs(v[:,0]),abs(v[:,0]).min())]
            h=hull2d((cut@self.R.T)[:,:2])
            item=dict(v=v,poly=h,id=p['id'],role=role,m=mobile)
            if mobile:self.movers.append(item)
            else:self.parts.append(item)
            if role.startswith('cover'):self.roofs.append(item)
        self.walk=any(o['role']=='finger' for o in self.movers)
        self.build()
    def xy(self,y,b):
        return (int(round((y-Y0)*self.s)),int(round(self.h*.5+b*self.s if self.top else (ZMAX-b)*self.s)))
    def line(self,yb,color,w=1):
        self.d.line([self.xy(*p) for p in yb],fill=color,width=round(S*w))
    def rect(self,a,b,c,d,color):
        x1,y1=self.xy(a,c);x2,y2=self.xy(b,d)
        self.d.rectangle((min(x1,x2),min(y1,y2),max(x1,x2),max(y1,y2)),fill=color)
    def shape(self,item,fill,stroke=None,offset=(0.,0.)):
        dy,dz=offset
        pts=np.rint(self.origin[:2]+self.s*(item['poly']+np.array([dy,0. if self.top else -dz]))).astype(int)
        p=[tuple(x) for x in pts]
        self.d.polygon(p,fill=fill)
        if stroke:self.d.line(p+[p[0]],fill=stroke,width=S)
    def build(self):
        self.static=Image.new('RGB',(self.w,self.h),'#38525F')
        self.d=ImageDraw.Draw(self.static)
        c=self.c
        if self.top:
            self.rect(-80,30,-20,20,'#D7E6E8')
            self.rect(-73.2,self.lip,-16,16,'#51727C')
            self.rect(self.lip,-self.lip,-16,16,'#336267')
        else:
            if self.walk:
                self.rect(-80,-21.675,-40,26,'#233B4A')
                self.rect(-21.675,22,-40,23,'#C6DADB')
            else:self.rect(-80,22,-40,23,'#C6DADB')
            self.rect(-14.8,14.8,-22,22,'#6FABA8')
            self.rect(-c['span']/2,c['span']/2,-22,22,'#418282')
            self.line([(-14.8,22),(14.8,22)],'#6EE0CF',1.4)
            self.rect(self.lip,-self.lip,52,89,'#45616E')
        for o in self.parts:self.component(o)
    def component(self,o,offset=(0.,0.)):
        role=o['role']; k=o['id']
        if self.top:
            if role in ('cover','lip_bridge','end_plate_back','throat_land_left','throat_land_right') or 'cover' in role:return
            if role.startswith('throat_flare'):return
            if role.startswith('throat_') or role.startswith('end_plate') or role in ('rear_wall','rail_left','rail_right'):
                self.shape(o,COVER,'#BDD4DA',offset);return
            if o['m']:
                self.shape(o,{1:'#466EAB',2:'#AC5654',3:'#9BCBCD',4:'#B97257'}[o['m']],'#BDD4DA',offset)
            elif 'bank' in role:self.shape(o,'#526F7D','#638795',offset)
            else:self.shape(o,'#3F5967','#83A6B0',offset)
        else:
            if 'bank' in role or role=='outrigger' or role.startswith(('throat_left','throat_right','throat_flare','throat_land','rail_')):return
            if o['m']:
                self.shape(o,{1:LEFT,2:RIGHT,3:'#6C9CA6',4:'#B97257'}[o['m']],'#D0E7E9',offset)
            else:self.shape(o,COVER,'#DBEBED',offset)
    def treadlines(self,shifts):
        # Trace each inner edge through the other half so both profiles are visible.
        for m,tint in [(1,'#80B7FF'),(2,'#FF8979')]:
            parts=[o for o in self.movers if o['m']==m and o['role']=='finger']
            edges=[]
            for o in parts:
                v=o['v']
                mid=v[np.isclose(abs(v[:,0]),abs(v[:,0]).min())]
                for y in sorted(set(mid[:,1])):
                    z=mid[mid[:,1]==y,2].max()
                    edges.append((y+shifts[m-1,0],z+shifts[m-1,1]))
            if len(edges):
                self.line(edges,'#152831',4.0)
                self.line(edges,tint,2.1)
    def guides(self,theta,shifts):
        c=self.c
        if self.top:
            # Transparent centerline and entrance plane.
            for y in np.arange(-72.,self.lip-1.,3.):self.line([(y,0),(y+1.15,0)],'#88ABB7')
            for o in self.roofs[:1]:
                y=o['v'][:,1].min()+(shifts[o['m']-1,0] if o['m'] else 0.)
                for x in np.arange(-16,16,2):self.line([(y,x),(y,x+1.1)],'#B9DADD',1.25)
            for x in np.arange(-15.,15.,2.):self.line([(self.lip,x),(self.lip,x+1)],LIP,1.4)
        else:
            for z in np.arange(14.,52.,2.):self.line([(self.lip,z),(self.lip,z+1.2)],LIP,1.4)
            self.line([(-c['span']*.5,c['seat']*cos(theta)),(c['span']*.5,c['seat']*cos(theta))],'#6DE0CB',2)
    def draw(self,state,theta,shifts,focus):
        page=self.static.copy()
        self.d=ImageDraw.Draw(page)
        if self.walk and not self.top:
            # Ghost the nearer half over the other so both edges remain visible.
            for m in (1,2):
                before=page.copy()
                for o in self.movers:
                    if o['m']==m:self.component(o,shifts[m-1])
                if m==2:
                    page=Image.blend(before,page,.60)
                    self.d=ImageDraw.Draw(page)
        else:
            for o in self.movers:self.component(o,shifts[o['m']-1])
        if not self.top and self.walk:self.treadlines(shifts)
        self.guides(theta,shifts)
        ids=np.arange(len(state))
        show=state[:,2]>-32
        if self.top:
            # See the low row from above. Remove bodies higher than this viewing plane.
            y=state[:,1]
            if self.walk:
                # Upper layers are hidden with a plane following the nominal 11 mm rise.
                zcut=26.+11*np.clip((y+70.15)/45.425,0.,1.)
            else:
                zcut=40.98+.52*np.maximum(-21.675-y,0.)
            show &= (state[:,2]<=np.where(y>=self.lip,31.,zcut)) & (state[:,2]>=3.5)
        rows=state[show]
        projected=np.column_stack([(rows[:,:3]@self.R.T)*self.s+self.origin,rows[:,3:]@self.R.T])
        rgb=np.array(page)
        visible=capsules(rgb,projected,ids[show],focus,self.r*self.s,self.half*self.s)
        img=Image.fromarray(cv2.resize(rgb,(self.w//S,self.h//S),interpolation=cv2.INTER_AREA))
        return img

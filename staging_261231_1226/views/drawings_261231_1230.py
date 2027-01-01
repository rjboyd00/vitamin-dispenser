"""Scaled side, plan, and end views generated from the archived collision solids."""
import sys, json
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parents[1]/'stairs_261231_0101/source'))
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Circle, Rectangle, FancyArrowPatch
from matplotlib import font_manager as fm
from scipy.spatial import ConvexHull
import numpy as np
from port_261231_0112 import WIDE, CAND, shape, cases
from datetime import datetime
POSE=json.loads((home/'poses_261231_1227.json').read_text())
navy='#112E43';muted='#466378';border='#C4D5DC';sky='#E5EFF3';pale='#F3F7F9';blue='#1355AC';teal='#00796F';amber='#F3A637';brown='#915001'; white='#FFFFFF';gray='#BCD1DB';drum='#7594A8'
mpl.rcParams.update({'font.family':'Avenir Next','pdf.fonttype':42,'axes.unicode_minus':False})
W,H=1600,1280
class Sheet:
    def __init__(self):
        self.fig=plt.figure(figsize=(W/100,H/100),facecolor=white)
        self.ax=self.fig.add_axes([0,0,1,1])
        self.ax.set(xlim=(0,W),ylim=(H,0));self.ax.axis('off')
    def label(self,x,y,s,size=20,color=navy,heavy=False,align='left',**kw):
        self.ax.text(x,y,s,ha=align,va='center',fontsize=.72*size,fontweight='bold' if heavy else 'normal',color=color,zorder=10,**kw)
    def box(self,x,y,w,h,c):self.ax.add_patch(Rectangle((x,y),w,h,fc=c,lw=0))
    def line(self,p,c=muted,lw=1,**kw):self.ax.plot(*np.array(p).T,color=c,lw=lw,solid_capstyle='round',**kw)
    def arrow(self,a,b,c,lw=1.5,scale=15,both=False):
        self.ax.add_patch(FancyArrowPatch(a,b,arrowstyle='<|-|>' if both else '-|>',mutation_scale=scale,lw=lw,color=c,zorder=7,shrinkA=0,shrinkB=0))
    def dot(self,x,y,r,fc,ec='none',alpha=1,lw=1,z=5):
        self.ax.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=lw,zorder=z,alpha=alpha))
    def poly(self,p,fc,ec='none',lw=1,alpha=1,z=3):
        self.ax.add_patch(Polygon(p,fc=fc,ec=ec,lw=lw,alpha=alpha,zorder=z,joinstyle='round'))
    def solid(self,part,proj,fc,ec=muted,lw=1,z=3):
        p=proj(np.asarray(part['vertices']));self.poly(p[ConvexHull(p).vertices],fc,ec,lw,z=z)
    def hdim(self,x,y,u,s,color=muted,dy=-17):
        for a in (x,u):self.line([(a,y-7),(a,y+7)],color,.9,zorder=6)
        self.arrow((x,y),(u,y),color,1,10,True)
        self.label((x+u)/2,y+dy,s,18,color,True,'center')
    def orbit(self,i,x,y):
        c=cases[POSE[i]['arm']];color=[blue,teal][i];sf=28
        def o(t):
            a=np.deg2rad(t)
            return np.array([x+sf*c.ry*np.sin(a),y-sf*c.rz*np.cos(a-np.deg2rad(max(0,c.delay-1000)))])
        self.line([(x-98,y),(x+98,y)],border,.8);self.line([(x,y-81),(x,y+81)],border,.8)
        self.line(o(np.linspace(0,360,240)).T,color,2.5)
        for a in ([22,202] if i==0 else [12,192]):self.arrow(o(a),o(a+10),color,1.3,18)
        self.dot(*o(0),5,white,color,lw=2)
        self.label(x,y-102,'Rail path',19,muted,True,'center')
        self.label(x,y+105,['2.4 mm radius','2.7 × 1.25 mm'][i],21,color,True,'center')
        self.label(x,y+132,['Circular stroke','Amplitude per axis'][i],18,muted,False,'center')
        self.label(x,y+156,['No phase lag between rails','Vertical motion lags by 25°'][i],17,muted,False,'center')
    def cap(self,r,index,proj,fc,ec,alpha,z):
        a=np.asarray(r['poses'][index]);u=a[3:];h=(r['length']-r['diameter'])/2
        t=np.linspace(0,np.pi*2,60)
        p=proj(np.array([a[:3]-h*u,a[:3]+h*u]))
        scale=np.linalg.norm(proj(np.array([[0,0,0],[0,1,0]]))[0]-proj(np.array([[0,0,0],[0,1,0]]))[1])
        cloud=np.vstack([x+(r['diameter']/2)*scale*np.stack((np.cos(t),np.sin(t)),1) for x in p])
        self.poly(cloud[ConvexHull(cloud).vertices],fc,ec,1.05,alpha,z)
    def side(self,i,loaded=False):
        r=POSE[i];arm=r['arm'];c=cases[arm];parts=shape(arm,'H24')
        j=39+783*i;color=[blue,teal][i];tint=['#DDEBFD','#CFEEE8'][i]
        self.box(j,133,738,683,pale);self.box(j,133,738,5,color)
        self.label(j+20,173,['A   /   14 Hz circular drive','B   /   18 Hz inclined drive'][i],30,color,True)
        self.label(j+20,209,['Wider bottle neck   ·   15–16 starting capsules','Original neck   ·   Seven starting capsules'][i],21,muted)
        sf=3.17;y0=709;x0=j+377
        X=lambda y:x0+sf*y
        Y=lambda z:y0-sf*z
        side=lambda v:np.c_[X(v[:,1]),Y(v[:,2])]
        by={o['id']:o for o in parts}
        for k in [12,13,14,36,37,38,50,53,54,55,56,57,58,59,62,65,66,67,121,125,129,48,49]:
            o=by[k]
            if k in (14,38):o=dict(o,vertices=[[x,y,min(z,144)]for x,y,z in o['vertices']])
            fc=drum if k>=121 else amber if k in [48,49] else gray if k in [62,58] else sky
            self.solid(o,side,fc,muted,.9)
        rails=[o for o in parts if o['role']=='capped_v' and o['move']==1]
        a,b=r['offset'] if loaded else (0,0)
        points=[]
        for o in rails:
            v=np.array(o['vertices']);v=v[(abs(v[:,0])==1.4)&(v[:,2]>5)]
            v[:,1]+=a;v[:,2]+=b;points.extend(side(v))
        poly=[(points[0][0],Y(4.2+b)),*points,(points[-1][0],Y(4.2+b))]
        self.poly(poly,tint,color,1.4)
        self.line(points,color,2.3,zorder=4)
        self.line([(X(-15.2),Y(0)),(X(15.2),Y(0))],white,1,ls=(0,(7,4)),zorder=5)
        self.label(X(0),Y(-8),'Drum',19,white,True,'center')
        self.orbit(i,j+578,360)
        gap=min(v[1] for v in by[49]['vertices'])-max(v[1] for v in by[48]['vertices'])
        assert np.isclose(gap,[30,23.8][i])
        self.hdim(X(-58-gap/2),Y(84),X(-58+gap/2),f'{gap:g} mm',brown,21)
        self.label(X(-58),Y(132),'Bottle',20,muted,True,'center')
        self.label(X(-58),Y(122),'40 mm',19,muted,False,'center')
        self.label(X(-58),Y(100),['30 mm','28 mm'][i],18,navy,True,'center')
        self.label(X(-17),Y(72),'Cover',17,muted,True,'center',bbox=dict(facecolor=sky,edgecolor='none',pad=1.7))
        if not loaded:
            self.label(X(-56.6),Y(62),'Drop',18,muted,True,'left')
            self.arrow((X(-58),Y(72)),(X(-58),Y(41)),muted,1.3,13)
            self.label(X(-48),Y(39),'Feed',18,color,True,'center')
            self.arrow((X(-60),Y(32)),(X(-33),Y(32)),color,1.6,14)
            self.label(j+14,619,'Rise',17,muted,True)
            self.label(j+14,644,f'{c.rise} mm',17,color,True)
            start=Y(27.48-c.rise);end=Y(27.48)
            self.line([(j+86,start),(X(-70.15),start)],color,.9,ls=':',zorder=5)
            self.line([(j+86,end),(X(-24.725),end)],color,.9,ls=':',zorder=5)
            self.arrow((j+90,start),(j+90,end),color,1,8,True)
            self.hdim(X(-70.15),723,X(-24.725),'45.425 mm run',color,21)
        else:
            for k in np.argsort(np.array(r['poses'])[:,0]):
                if k!=r['seat']:self.cap(r,k,side,tint,color,.67,5)
            self.cap(r,r['seat'],side,amber,brown,1,6)
            self.label(X(-48),Y(-9),f"{len(r['poses'])} capsules",20,color,True,'center')
        self.label(j+473,563,'5 teeth',21,color,True)
        self.label(j+473,591,'9.085 mm pitch',19,navy)
        self.label(j+473,618,'2.7 mm step height',19,navy)
        self.label(j+473,665,['30 mm clear outlet','23.8 mm clear outlet'][i],20,brown,True)
        self.label(j+473,695,['Flush lower ledges','2.1 mm ledge per side'][i],18,muted)
        self.label(j+473,736,['48 / 72 clean fills','55 / 72 clean fills'][i],21,color,True)
        self.label(j+473,765,['13 fills flagged, 0 stalls','7 fills flagged, 12 stalls'][i],18,muted)
    def plan(self,i,x,y,sf,loaded=False):
        r=POSE[i];parts=shape(r['arm'],'H24')
        X=lambda u:x+sf*u;Y=lambda v:y+sf*v
        proj=lambda v:np.c_[X(v[:,1]),Y(v[:,0])]
        a,b=r['offset'] if loaded else (0,0)
        for o in parts:
            if o['role']=='capped_v':
                v=np.array(o['vertices']);v[:,1]+=a
                self.solid(dict(o,vertices=v),proj,['#DDEBFD','#CFEEE8'][o['move']-1],[blue,teal][o['move']-1],1.05)
            if o['role']=='outrigger':self.solid(o,proj,sky,gray)
        for side in (-1,1):
            self.box(X(-21.675),Y(0 if side>0 else -16),9*sf,16*sf,sky)
            self.box(X(-12.375),Y(0 if side>0 else -16),24.75*sf,16*sf,gray)
        self.box(X(-12.375),Y(-4.8),24.75*sf,9.6*sf,white)
        self.box(X(-21.675),Y(-1.8),9*sf,3.6*sf,white)
        if loaded:
            for k in np.argsort(np.array(r['poses'])[:,2]):
                if k!=r['seat']:self.cap(r,k,proj,'#CCE0F1',navy,.71,5)
            self.cap(r,r['seat'],proj,amber,brown,1,6)
        else:
            self.label(X(-48),Y(-5.5),'Left',18,blue,True,'center')
            self.label(X(-48),Y(5.5),'Right',18,teal,True,'center')
            self.label(X(0),Y(0),'Pocket',19,muted,True,'center')
            self.hdim(X(-12.375),Y(19),X(12.375),'24.75 mm',muted,21)
            self.arrow((X(-69),Y(19)),(X(-29),Y(19)),navy,1.3,14)
            self.label(X(-49),Y(19)+21,'Both rails in phase',18,navy,True,'center')
    def end(self):
        parts=shape(WIDE,'H24')
        self.label(44,849,'Shared layout  /  Top view',23,navy,True)
        self.plan(0,499,1007,6)
        self.label(655,849,'Rail section  /  Looking forward',23,navy,True)
        sx=866;sy=1019;sf=16
        X=lambda u:sx+u*sf;Y=lambda v:sy-v*sf
        for o in [o for o in parts if o['role']=='capped_v' and min(v[1]for v in o['vertices'])<-70]:
            v=np.array(o['vertices']);v=v[np.isclose(v[:,1],v[:,1].min())]; z0=v[(abs(v[:,0])==1.4)&(v[:,2]>5),2][0]
            v[:,2]=np.maximum(-4,v[:,2]-z0)
            self.solid(dict(o,vertices=v),lambda v:np.c_[X(v[:,0]),Y(v[:,2])],['#DDEBFD','#CFEEE8'][o['move']-1],[blue,teal][o['move']-1],1.5)
        self.hdim(X(-5.03),908,X(5.03),'10.06 mm mouth',navy)
        for t in [-5.03,5.03]:self.line([(X(t),916),(X(t),Y(3.63))],muted,.95,ls=':')
        self.hdim(X(-1.4),1115,X(1.4),'2.80 mm gap',navy,23)
        for t in [-1.4,1.4]:self.line([(X(t),Y(-4)),(X(t),1110)],muted,.95,ls=':')
        self.label(1126,849,'Drum  /  End section',23,navy,True)
        cx=1323;cy=1025;sf=4.34
        for o in parts:
            if o['id'] in (121,122,123,124,126,127,128):
                self.solid(o,lambda v:np.c_[cx+sf*v[:,0],cy-sf*v[:,2]],gray,muted,.7)
        self.hdim(cx-4.8*sf,905,cx+4.8*sf,'9.60 mm slot',navy)
        self.label(cx,cy+5,'Ø 44 mm',20,navy,True,'center')
        t=np.linspace(-1.1,1.4,71)
        path=np.c_[cx+122*np.cos(t),cy+122*np.sin(t)]
        self.line(path,teal,1.35);self.arrow(path[-4],path[-1],teal,1.45,14)
    def draw(self,loaded):
        self.box(0,0,W,7,teal)
        self.label(40,38,'OPEN DISPENSER     /     LARGE CAPSULES     /     SHAKER OFF',18,teal,True)
        self.label(1558,38,['MODEL GEOMETRY     •     01','SIMULATED POSES     •     02'][loaded],18,muted,True,'right')
        self.label(39,86,['Two ways to drive the V staircase','How the capsules reach the drum'][loaded],43,navy,True)
        for i in range(2):self.side(i,loaded)
        if loaded:
            for i in range(2):
                j=39+783*i
                self.label(j+17,840,'Top view  /  Cover hidden',23,navy,True)
                self.plan(i,j+564,997,6.7,True)
                self.label(j+17,1144,['Gold marks the seated capsule.','Capsules above the drum are still waiting.'][i],19,muted)
        else:self.end()
        self.line([(42,1174),(1558,1174)],border,.9)
        if loaded:
            self.label(40,1206,'Matched example at 1.330 s   •   BI1, 23.06 × 8.34 mm   •   Seed 155401   •   Other capsules can overlap in projection.',21,navy,True)
            self.label(40,1243,'Both first turns released one capsule. Each design’s totals cover 72 starting arrangements and six capsule profiles.',20,muted)
        else:
            self.label(40,1206,'Model B started with seven capsules. Neither model includes a staging reservoir. Load and geometry both changed.',21,navy,True)
            self.label(40,1243,'Clean fills had five single exits and no sustained load warning. These results still need physical testing.',20,muted)
        return self.fig
if __name__=='__main__':
    t=datetime.now().strftime('%y%m%d_%H%M')
    if (home/f'feeder_designs_{t}.pdf').exists():raise FileExistsError('Choose a fresh timestamp.')
    with PdfPages(home/f'feeder_designs_{t}.pdf') as output:
        for b,tag in enumerate(['geometry','capsules']):
            f=Sheet().draw(b)
            f.savefig(home/f'{tag}_{t}.png',dpi=130)
            output.savefig(f)
            f.savefig(home/f'proof_{tag}_{t}.png',dpi=74)
            plt.close(f)
    print(t)

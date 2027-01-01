"""Orthographic projections of the actual replay poses and representative contact regions."""
from balance_261231_0109 import HERE,read,datetime,key
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from matplotlib.colors import to_rgba
from scipy.spatial import ConvexHull

ink='#0E2E43'
teal='#00695D'
muted='#486777'
pale='#EEF4F6'
edge='#91AAB8'
blue='#2060AE'
orange='#B04925'
gold='#FFBD45'
white='#FFFFFF'
def capsule(ax,r,basis,fill,line,opacity=1,width=1.5):
    x,y=basis
    c=np.array([float(r[x]),float(r[y])])
    vec=np.array([float(r['u'+x]),float(r['u'+y])])
    rad=float(r['diameter'])/2
    h=float(r['length'])/2-rad
    az=np.linspace(0,2*np.pi,100)
    q=np.stack((np.sin(az),np.cos(az)),axis=1)*rad
    p=np.concatenate([c+h*vec+q,c-h*vec+q])
    ax.add_patch(Polygon(p[ConvexHull(p).vertices],facecolor=to_rgba(fill,opacity),edgecolor=line,lw=width))
def panel(ax,xlim,ylim):
    ax.set(xlim=xlim,ylim=ylim,aspect='equal')
    ax.axis('off')
def sidebar(ax,items,chosen,first):
    panel(ax,(-84,-32),(68,149))
    for side in (-1,1):
        v=np.array([[20,144],[20,116],[14,110],[14,88],[16,88],[16,110],[22,116],[22,144]],float)
        v[:,0]=side*v[:,0]-58
        ax.add_patch(Polygon(v,color=edge))
        ax.add_patch(Rectangle((-58+(-17.9 if side==-1 else 11.9),88),6,4,color=orange if first else muted))
        if not first:
            ax.plot([-58+14*side,-58+20*side],[110,116],lw=4,color=orange)
            ax.plot([-58+14*side,-58+14*side],[106,110],lw=4,color=orange)
    ax.add_patch(Rectangle((-80,144),44,2,color=edge))
    ax.plot([-81,-35],[88,88],color=muted,ls='--',lw=1)
    for r in sorted(items,key=lambda s:int(s['id']) in chosen):
        if int(r['id']) in chosen:capsule(ax,r,'yz','#FCB98B',orange,.72)
        else:capsule(ax,r,'yz','#B7CEDB',muted,.36,.75)
    ax.text(-58,68.5,'Bottle outlet at 88 mm',color=muted,fontsize=10,ha='center')
def overhead(ax,items,leader,t):
    panel(ax,(-77,-3),(-23,24))
    ax.add_patch(Rectangle((-73.2,-16),60.525,32,facecolor=pale,edgecolor=edge))
    ax.add_patch(Rectangle((-21.675,-16),9,32,facecolor='#D2E7E3'))
    ax.axvline(-12.675,ymin=.12,ymax=.89,color=teal,lw=2)
    for sign in [-1,1]:
        a=-70.15+sign*2.4*np.sin(24*np.pi*t)
        for j in range(5):
            ax.add_patch(Rectangle((a+j*9.085,-9.45 if sign>0 else 1.4),9.085,8.05,facecolor='#D8E6ED',edgecolor=edge,lw=1))
    for r in items:
        if r['id']!=leader['id']:capsule(ax,r,'yx','#88DDD4',teal,.35,1.2)
    r=next(s for s in items if s['id']==leader['id'])
    capsule(ax,r,'yx',gold,'#7E490B')
    ax.text(-8,0,'Drum',color=teal,rotation=90,ha='center',va='center',fontweight='bold')
    end=-12.675+float(leader['nose'])
    ax.annotate('',(-12.675,19.5),(end,19.5),arrowprops=dict(arrowstyle='<->',color=orange,lw=1.5))
    ax.text((end-12.675)/2,21,f"{-float(leader['nose']):.1f} mm short",fontsize=11,color=orange,ha='center',fontweight='bold')
    ax.text(-43,-21,'Feed direction  →',ha='center',fontsize=10,color=teal,fontweight='bold')
def label(fig,x,y,s,size=13,color=ink,bold=False):
    fig.text(x,y,s,fontsize=size,color=color,fontweight='bold' if bold else 'normal',va='top')
def main():
    contacts=read('contacts')
    leaders=read('leaders')
    bottle=read('bottle')
    fig=plt.figure(figsize=(13.8,9.5),facecolor=white)
    label(fig,.035,.967,'Why capsules stayed upstream',24,ink,True)
    label(fig,.035,.918,'Two simulated fills at the fifth closure  •  Original H24 feeder  •  No separate shaker',13,muted)
    for j,(case,seed,caption,detail) in enumerate([
        ('size00',155303,'A   One capsule cleared the bottle','Two ledges at the outlet carried 36%\nof the trapped load.'),
        ('BJ1',155303,'B   Seven cleared the bottle and one exited','The shoulder and neck supported the pile.\nThe outlet ledges carried no load.')]):
        y=.86-.394*j
        k=(case,seed,5)
        r=next(s for s in leaders if key(s)==k)
        raw=[a for a in contacts if key(a)==k]
        hits=[a for a in bottle if key(a)==k]
        retained={a['id'] for a in hits if a['role']=='crossing' and float(a['top_mm'])>=88}
        picked={int(a['id']) for a in hits if a['role'] in (['neck_land'] if not j else ['neck','bottle_shoulder']) and float(a['jz'])>.1}
        label(fig,.035,y,caption,16,ink,True)
        label(fig,.04,y-.04,'Bottle  /  side view',11,muted,True)
        label(fig,.255,y-.04,'Channel  /  top view',11,muted,True)
        sidebar(fig.add_axes([.03,y-.36,.18,.30]),[a for a in raw if a['id'] in retained],picked,not j)
        overhead(fig.add_axes([.216,y-.35,.36,.285]),[a for a in raw if a['id'] not in retained],r,float(hits[0]['closure_s']))
        label(fig,.606,y-.059,detail,12,orange,True)
        label(fig,.606,y-.143,'Leading capsule during the 0.56 s dwell',12,ink,True)
        label(fig,.606,y-.18,f"Forward {float(r['forward']):.2f} mm    Backward {float(r['reverse']):.2f} mm",12,muted)
        label(fig,.606,y-.217,f"Net {float(r['delta']):+.2f} mm    Angle to track {float(r['yaw']):.1f}°",12,muted)
        label(fig,.606,y-.254,f"Net impulse from teeth {float(r['moving_net']):+.2f} mN·s",12,muted)
        label(fig,.606,y-.301,f"{case}   /   Seed {seed}   /   Capsule {r['id']}   /   {int(r['below'])} in channel",10,muted)
        fig.add_artist(plt.Line2D([.035,.962],[y-.37,y-.37],color='#CDDBE2',lw=1))
    label(fig,.035,.073,'Orange marks capsules contacting highlighted bottle surfaces. Gold marks the leader. Pale shapes can overlap in projection.',10.5,muted)
    label(fig,.035,.047,'Each view shows a separate region at its own scale. The model uses rigid capsules. Physical performance remains unmeasured.',10.5,muted)
    path=HERE/f"projection_{datetime.now().strftime('%y%m%d_%H%M')}.png"
    if path.exists():raise FileExistsError(path)
    fig.savefig(path,dpi=135)
    plt.close(fig)
    print(path)
if __name__=='__main__':main()

"""Direct projections of the capsule and wall geometry at selected missed closures."""
from diagnose_261231_1434 import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull
from matplotlib.patches import Polygon
from datetime import datetime
navy='#103145';teal='#006F68';slate='#466378';blue='#BBD5DD';orange='#FFBF53';brown='#964D09';faint='#F3F7F8'
mpl.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42})
examples=[('size00',155505,6),('BJ1',155504,7),('BI1',155506,5)]
lines=['One capsule spans both sides','Two capsules form a bridge','The nose enters at an angle']
notes=['Capsule 2 touched both wings in 992 of\n1,120 samples. It contacted the fixed\ncover as well in 879 of those samples.',
       'Capsules 6 and 7 linked the wings for\n1,019 of 1,120 samples. Neither capsule\nspanned the opening by itself.',
       'Capsule 6 reached 4.9 mm past the lip\nat 39.5° from horizontal. It missed twice\nand exited on turn 7.']
c=group(list(csv.DictReader((here/'support_261231_1434.csv').open())),'pill','seed','turn')
m,*_=identify()
fig=plt.figure(figsize=(15.6,7.4))
def label(x,y,t,f=13,cl=navy,b=False,ha='left'):
    fig.text(x,y,t,fontsize=f,ha=ha,va='top',weight='bold' if b else 'normal',color=cl,linespacing=1.43)
label(.027,.966,'Why the 12 mm shelf missed a turn',24,navy,True)
label(.027,.896,'Selected simulated closures   /   Gold marks the blocking capsules. The remaining pile is hidden so the contact geometry is visible.',13,slate)
for i,(name,seed,turn) in enumerate(examples):
    p=next(p for p in work if p['pill']==name and p['seed']==seed)
    r=next(x for x in m if (x['pill'],x['seed'],x['turn'])==(name,seed,turn))
    g=c[(name,str(seed),str(turn))]
    j=.027+.322*i
    label(j,.823,lines[i],14,teal,True)
    label(j,.775,f"{name}   /   Seed {seed}   /   Turn {turn}",11.5,slate)
    ax=fig.add_axes([j,.30,.300,.43]);ax.set_facecolor(faint)
    ax.set_aspect('equal',adjustable='datalim');ax.set_xticks([]);ax.set_yticks([])
    for spine in ax.spines.values():spine.set_visible(False)
    k=int(i==2)
    def hull(v,col,edge):
        q=v[ConvexHull(v).vertices];ax.add_patch(Polygon(q,fc=col,ec=edge,lw=1.5))
    for o in shape(SLIM,'H24'):
        v=np.array(o['vertices'])
        if i<2 and o['id'] in (130,131,68,94):hull(v[:,[0,2]],teal if o['id']>=130 else blue,navy)
        elif i==2 and o['id'] in (58,62,66,67,55,121,125,129):hull(v[:,[1,2]],blue,slate)
    if i<2:
        ax.set(xlim=(-23,23),ylim=(37,68))
        ax.annotate('',(-6,43),(6,43),arrowprops=dict(arrowstyle='<->',color=navy))
        ax.text(0,40,'12 mm',ha='center',fontsize=12,color=navy,fontweight='bold')
        ax.text(0,64,'End view',ha='center',fontsize=11,color=slate)
    else:
        ax.set(xlim=(-35,15),ylim=(9,43))
        ax.axvline(-12.675,color=teal,ls='--',lw=1.2)
        ax.text(-11.5,39,'Lip',color=teal,fontweight='bold',ha='left')
        ax.text(0,19,'Pocket',color=slate,ha='center',fontsize=12)
        ax.text(3,33,'Side view',color=slate,ha='center',fontsize=11)
    for a in [[2],[6,7],[6]][i]:
        b=g[a];point=np.array([float(b[key]) for key in ['xy'[k],'z']]);u=np.array([float(b[key]) for key in ['u'+'xy'[k],'uz']])
        t=np.linspace(0,np.pi*2,80);rad=p['diameter']/2;h=p['length']/2-rad
        cloud=np.vstack([point+s*h*u+rad*np.c_[np.cos(t),np.sin(t)] for s in [-1,1]])
        hull(cloud,orange,brown)
        ax.text(*point,str(a),ha='center',va='center',fontsize=12,color=navy,fontweight='bold')
    label(j,.256,notes[i],12.7,navy)
label(.027,.079,'Contact samples are 0.5 ms apart in a 0.56 s loading window. Projections show closure poses. Contact histories include earlier poses.',12,slate)
stamp=datetime.now().strftime('%y%m%d_%H%M')
fig.savefig(here/f'locations_{stamp}.png',dpi=122)
fig.savefig(here/f'locations_{stamp}.pdf')
fig.savefig(here/f'proof_{stamp}.png',dpi=74)
print(stamp)

"""Render the historical contact map and late physical trap as an axial slice."""
from pathlib import Path
import json,csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull
D=Path(__file__).resolve().parent
r=[q for q in csv.DictReader(open(D/'contacts_270101_1307.csv'))if q['option']=='shared'and q['overlap_flag']=='True']
a=json.loads((D/'slice_270101_1311.json').read_text())
navy='#183449';teal='#118272';amber='#E78A22';red='#C84D3C'
plt.rcParams.update({'font.size':11,'text.color':navy,'axes.labelcolor':navy,'xtick.color':navy,'ytick.color':navy})
fig,(l,h)=plt.subplots(1,2,figsize=(14,6.3),dpi=150)
fig.subplots_adjust(left=.08,bottom=.22,right=.97,top=.76,wspace=.25)
fig.text(.055,.92,'A falling pile and a trapped tablet leave different signatures',fontweight='bold',fontsize=20)
fig.text(.055,.855,'Three shared inserts   /   864 starts across two panels   /   278 overlap flags and 13 opposing-force flags',fontsize=13)
for ax in (l,h):
    ax.spines[['top','right']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(color='#e6ebef',lw=.7)
for kind,name,c in [('tablet+tablet','Tablet pair',teal),('stair+tablet','Stair',amber),('tablet+wing','Wing',red)]:
 d=[q for q in r if q['peak_parts']==kind]
 l.scatter([float(q['peak_s'])*1000 for q in d],[float(q['peak_z'])for q in d],s=29,edgecolors='white',lw=.4,color=c,alpha=.85,label=name+'  '+str(len(d)))
l.set(xlim=(85,165),ylim=(20,80),xlabel='Time of deepest overlap after launch (ms)',ylabel='Height above drum axis (mm)')
l.legend(frameon=False,ncol=3,loc='upper left',fontsize=9)
l.set_title('A    Every peak was above the first steps',loc='left',fontweight='bold',pad=10)
h.set(xlim=(-7.5,12.5),ylim=(12,26),xlabel='Transverse position (mm)',ylabel='Height above drum axis (mm)')
h.set_aspect('equal',adjustable='box')
for g in a['items']:
 p=np.array(g['vertices']);y=a['y']
 if not p[:,1].min()<y<p[:,1].max():continue
 v=ConvexHull(p).simplices
 u=p[v.ravel()];w=p[np.roll(v,1,axis=1).ravel()];m=(u[:,1]-y)*(w[:,1]-y)<0
 u=u[m];w=w[m]
 z=(u+(w-u)*((y-u[:,1])/(w[:,1]-u[:,1]))[:,None])[:,[0,2]]
 if len(z)<3:continue
 z=z[ConvexHull(z).vertices]
 col=dict(jaw='#9385B4',frame='#587087',drum='#BDD7D8',tablet='#FFC452')[g['name']]
 h.fill(*z.T,color=col,edgecolor=navy,lw=.6,zorder=5 if g['name']=='tablet'else 2)
h.set_title('B    Caplet 3635 stuck for 995 ms',loc='left',fontweight='bold',pad=10)
h.text(-6,15,'Drum',zorder=9,fontweight='bold');h.text(7,25.2,'Frame',zorder=9,color='white',fontweight='bold')
h.annotate('Lip',xy=(4.88,21.92),xytext=(1.5,24.6),arrowprops=dict(arrowstyle='->',color=red,lw=2),color=red,fontweight='bold',zorder=12)
fig.text(.055,.087,'A   Each dot is one start with more than 0.25 mm simulated overlap. The first and last exceedances were at 93 and 159 ms.')
fig.text(.055,.04,'B   Actual mesh section at Y = −3.56 mm, t = 3.04 s. The stationary lip and tilted pocket floor oppose each other. Forces are uncalibrated.')
fig.savefig(D/'diagnostic_270101_1312.png')

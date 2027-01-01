"""Projected simulated capsule positions at closure with simplified engineering sections."""
from pathlib import Path
from datetime import datetime
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Circle,Rectangle
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull

root=Path(__file__).resolve().parent
data=json.loads(next(root.glob('snapshots*json')).read_text())
navy='#123747'; muted='#516E7C'; grey='#D6E4E9'; bg='#F1F6F7'; teal='#00897F'; ochre='#D56D31'
stamp=datetime.now().strftime('%y%m%d_%H%M')
def polygon(ax,p,color=grey,line=muted,**kw):
    ax.add_patch(Polygon(np.array(p),fc=color,ec=line,linewidth=1.05,**kw))
def label(ax,x,y,text,sz=10,col=navy,weight='normal',ha='left'):
    ax.text(x,y,text,fontsize=sz,color=col,weight=weight,ha=ha,va='center')
def pills(ax,k,proj):
    d=data[k]
    q=np.array(d['pose']['q'])
    L,D=d['cfg']['length'],d['cfg']['diameter']
    for j in q[:,1-proj].argsort():
        xyz=q[j,:3]
        u=Rotation.from_quat(q[j,[4,5,6,3]]).as_matrix()[:,2]
        t=np.arange(81)*np.pi/40
        ends=np.array([xyz+v*(L-D)*u/2 for v in [1,-1]])[:,[proj,2]]
        clouds=(ends[:,None,:]+np.c_[np.cos(t),np.sin(t)]*D/2).reshape(-1,2)
        fg=j==d['pose']['candidate']
        polygon(ax,clouds[ConvexHull(clouds).vertices],ochre if fg else '#A7DFD4' if abs(xyz[1-proj])<4 else '#D4EDE8',
                '#AC4925' if fg else '#197F78',alpha=.96 if fg else .80)
        ax.plot(*ends.T,color='#FBE9C9' if fg else '#579B97',lw=.95,alpha=.85)
def save(fig,prefix):
    for ext in ['pdf','png']:
        fig.savefig(root/f'{prefix}_{stamp}.{ext}',dpi=185,bbox_inches='tight',pad_inches=.08,facecolor='white')
def slide():
    fig,axs=plt.subplots(1,2,figsize=(11.2,5.3))
    for ax,k,title in zip(axs,['flat','roof'],['Flat slide','Covered V groove']):
        ax.axis('off');ax.set_aspect('equal')
        ax.set_xlim(-83,24);ax.set_ylim(6,107)
        h=data[k]['cfg']['lane']/2
        ax.add_patch(Rectangle((-82,7),105,99,fc=bg,ec='none'))
        for y in [-72,-46]:polygon(ax,[(y,88),(y,98),(y+2,98),(y+2,88)])
        polygon(ax,[(-78,89),(-78,23),(-73.2,23),(-73.2,89)])
        polygon(ax,[(-73.2,88),(-73.2,93),(-69.9,93),(-69.9,88)])
        polygon(ax,[(-46.1,88),(-46.1,93),(h,93),(h,88)])
        polygon(ax,[(h,22.6),(h+4,22.6),(h+4,93),(h,93)])
        polygon(ax,[(-73.2,29+.55*(73.2-h)),(-h,29),(-h,22.6),(-73.2,22.6)])
        if k=='roof':
            polygon(ax,[(-40,88),(-40,29+.55*(40-h)+21),(-30,29+.55*(30-h)+13.5),(-h,42.5),(-h,88)],'#BADAD7',teal)
            label(ax,-26,74,'Cover',11,navy,'bold','center')
        polygon(ax,[(-14.8,22),(-12.375,22),(-12.375,12.95),(12.375,12.95),(12.375,22),(14.8,22),(14.8,7.5),(-14.8,7.5)],navy,navy)
        pills(ax,k,1)
        label(ax,-79,102.5,title,14,navy,'bold')
        ax.annotate('',xy=(-26,29),xytext=(-54,44.4),arrowprops=dict(arrowstyle='-|>',lw=2,color=navy))
        label(ax,-72,39,'29° incline',10,navy,'bold')
        label(ax,-74,13,'Section across the slide',9,navy,'bold')
        p=[(-14,9),(-14,6),(-.2,-4),(.2,-4),(14,6),(14,9),(17,9),(17,-7),(-17,-7),(-17,9)] if k=='roof' else [(-14,9),(-14,-3),(14,-3),(14,9),(17,9),(17,-7),(-17,-7),(-17,9)]
        inset=ax.inset_axes([.105,.093,.36,.18])
        inset.axis('off');inset.set_xlim(-19,19);inset.set_ylim(-8,11);inset.set_aspect('equal')
        if k=='roof':
            p=[(-14,9.8),(-.2,-4),(.2,-4),(14,9.8),(17,9),(17,-7),(-17,-7),(-17,9)]
            polygon(inset,[(-15,7.8),(15,7.8),(15,10),(-15,10)],'#BADAD7',teal)
        polygon(inset,p)
        inset.add_patch(Circle((0,1.88 if k=='roof' else 1.3),4.28,fc='#A7DFD4',ec=teal))
    fig.subplots_adjust(wspace=.035,left=.01,right=.99,top=.99,bottom=.01)
    save(fig,'approach')
def tube():
    fig,axs=plt.subplots(1,3,figsize=(11.2,3.2))
    for ax,k in zip(axs,['shallow','half','lip']):
        c=data[k]['cfg'];B=c['bore'];R=c['outer'];r=c['inner'];z=c['hub_z'];half=c['shell']/2
        ax.axis('off');ax.set_aspect('equal')
        ax.set_xlim(-15,15);ax.set_ylim(5,32)
        ax.add_patch(Rectangle((-14,5),28,27,fc=bg,ec='none'))
        for sign in [-1,1]:
            a=np.linspace(-np.arccos(5.3/B),np.arccos(4.875/B),34)
            polygon(ax,[(sign*13,26),(sign*13,5.5),(sign*5.9,5.5),*zip(sign*B*np.cos(a),z+B*np.sin(a)),(sign*4.875,26)])
        a=np.linspace(-np.pi/2-np.deg2rad(half),-np.pi/2+np.deg2rad(half),40)
        polygon(ax,[*zip(R*np.cos(a),z+R*np.sin(a)),*zip(r*np.cos(a[::-1]),z+r*np.sin(a[::-1]))],teal,navy)
        pills(ax,k,0)
        ax.add_patch(Rectangle((-15,27),30,12,fc='white',ec='none',zorder=4))
        ax.text(0,29.2,{'lip':'222°  •  curled lip','half':'180°  •  half-pipe','shallow':'138°  •  shallow'}[k],
                zorder=5,color=navy,weight='bold',fontsize=13,ha='center')
    fig.subplots_adjust(wspace=.01,left=.005,right=.995,top=.99,bottom=.01)
    save(fig,'shells')
if __name__=='__main__':slide();tube()

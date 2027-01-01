"""Independent clearance of nominal, shifted, and deeper strokes, and seated-body contact."""
from handoff_270101_1534 import *
def travel():
    v=np.load(D.parent/'jaw_check_270101_1532'/'solids_270101_1533.npz')
    old=specs()
    for j in [157,158]:
        origin=np.array(old[j-2]['points'])
        assert np.allclose(origin,v[f'0.0_{j}'])
        assert np.allclose(origin+([3.4,0,0] if j==157 else [-3.4,0,0]),v[f'3.4_{j}'])
    _,rows=panel()
    out=[]
    for gap,ofs in [(g,0.) for g in GAPS]+[(3.3,x)for x in [-1.35,-.85,.85,1.35]]:
        stroke=(10.1-gap)*.5
        delta=np.array([[float(z[k]) for k in ('dx','dz')] for z in rows])
        margin=[]
        for x,z in [(0.,22.65),(-3.5,22.35),(3.5,22.35)]:
            a=np.maximum(0,gap*.5-np.abs(x+delta[:,0]-ofs))
            b=np.maximum(0,22.85-z-delta[:,1])
            margin.append(np.hypot(a,b)-.15)
        m=np.min(margin,axis=0)
        out.append(dict(gap=gap,offset=ofs,stroke=stroke,peak_command_mm_s=np.pi*stroke/.15,
               witness_x=36-stroke+.10,tail_overhang=5-stroke,rotor_clear=np.hypot(max(gap/2-abs(ofs),0),22.85)-22,
               min_beam_clear=m.min(),center_spot_clear=min(margin[0]),clips=sum(m<0),risk_plus005=sum(m<.05),
               worst_seed=rows[m.argmin()]['seed']))
    table('hardware',out)

def seated():
    ids,_=panel()
    out=[]
    gaps=[3.3,2.7,2.6,2.4,2.2,2.]
    for i in ids:
        # Quasi-static placement at no pitch or yaw. Roll angle forced, not equilibrated.
        for a in list(range(0,31))+[35,40,45,50,55,60,65,70,75,80,85,90]:
            sec=Section(i,a,0.)
            q=sec.q
            if np.max(abs(sec.x))>3.385:continue
            z0=17.7+max(np.maximum(abs(sec.x)-1.5,0)*.65/1.885-sec.z)
            y=q+[0.,z0]
            radius=np.linalg.norm(y,axis=1).max()
            # Per-side first-contact half gap. Only the part of the silhouette in the
            # slab 22.85..24.85 matters. Include intersections at all three break heights.
            silhouette=[y[(y[:,1]>=22.85)&(y[:,1]<=24.85)]]
            for level in [22.85,23.3,24.85]:
                u=np.divide(level-y[:,1],sec.dz,where=abs(sec.dz)>1.e-12,out=np.full_like(sec.dz,np.inf))
                ok=(u>=0)&(u<=1)
                silhouette.append(y[ok]+u[ok,None]*np.c_[sec.dx,sec.dz][ok])
            w=np.vstack(silhouette)
            stroke=np.maximum(w[:,1]-23.30,0)/S
            left=(-w[:,0]-stroke).max(initial=0.)
            right=(w[:,0]-stroke).max(initial=0.)
            out.append(dict(case=i,angle=a,center=z0,top=y[:,1].max(),radius=radius,limit_left=left,limit_right=right))
    table('roll_limits',out)
    summary=[]
    for g in gaps:
        for a in sorted({z['angle']for z in out}):
            choices=[z for z in out if z['angle']==a]
            contact=[z for z in choices if 2*max(z['limit_left'],z['limit_right'])>g+1.e-6]
            bilateral=[z for z in choices if 2*min(z['limit_left'],z['limit_right'])>g+1.e-6]
            summary.append(dict(gap=g,angle=a,seatable=len(choices),radial22=sum(t['radius']>22 for t in choices),
                     blocked=len(contact),opposed=len(bilateral),free_but_high=sum(t['radius']>22 and t not in contact for t in choices)))
    table('roll_summary',summary)
def aperture():
    # A sufficient barrier at Z23.25. Every inscribed sphere must pass that height.
    # A sphere needs its center downstream of Y -12.675 + r at that crossing.
    # Once inside the jaw Y-span, opposing faces span the full Z-level.
    ids,_=panel()
    r=min(central_ball(i)['sphere_diameter']/2 for i in ids)
    assert r>1.54
    out=[]
    for g in [3.3,2.7,2.6,2.4,2.2]:
        for tongue in [0.,.5,.75,1.,1.5,2.,2.6]:
            setback=max(0.,.675+tongue-r)
            # At a worst-side corner, the center must be this far from each inner edge.
            limit=2*np.sqrt(max(0.,r**2-setback**2))
            out.append(dict(gap=g,tongue=tongue,r=r,end_distance=setback,
              max_gap_for_block=limit,blocks_all=g<limit,blocks_with_extra_030=g+.30<limit))
    table('setback',out)
if __name__=='__main__':travel();aperture();seated()

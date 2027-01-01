"""Read saved 5 ms poses only. Requires NumPy and SciPy. No solver calls."""
from pathlib import Path
from collections import defaultdict, Counter
from itertools import product
import csv, json
import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT/'input/fresh_261230_1114.json').read_text())['configs']['G140-L04']
ARMS = ('stock','ease','dip','crest')
SEEDS = range(155941,155989)
DEEP = .10  # Geometric diagnostic threshold in mm on both sides, not a force estimate.


def dot(a,b):
    return np.sum(a*b,axis=-1)


def closest(c,h,a,d):
    """Closest pair of points on segments [c-h,c+h] and [a,a+d]."""
    u,w = 2*h,c-h-a
    A,B,C,D,E = dot(u,u),dot(u,d),dot(d,d),dot(u,w),dot(d,w)
    det = A*C-B*B
    s = np.divide(B*E-C*D,det,out=np.full(len(c),.5),where=det>1e-12*A*C).clip(0,1)
    t = ((E+B*s)/C).clip(0,1)
    s = ((B*t-D)/A).clip(0,1)
    return c-h+u*s[:,None],a+d*t[:,None]


class Surface:
    """Capsule segment to a convex part, using projected tips and true hull edges."""
    def __init__(self,part,label):
        self.label = label
        self.group = part['move']
        self.v = v = np.asarray(part['vertices'],float)
        self.lo,self.hi = v.min(0),v.max(0)
        hull = ConvexHull(v)
        eq = hull.equations
        self.n,self.offset = eq[:,:3],eq[:,3]
        faces = defaultdict(list)
        for tri,n in zip(hull.simplices,self.n):
            for i,j in zip(tri,np.roll(tri,1)):
                faces[tuple(sorted((i,j)))].append(n)
        self.edges = [(v[i],v[j]-v[i]) for (i,j),ns in faces.items() if np.linalg.norm(ns[0]-ns[1])>1e-6]

    def probe(self,c,h,r,shift):
        x = c-shift
        m = np.where(np.all((x+abs(h)+r>=self.lo)&(x-abs(h)-r<=self.hi),axis=1))[0]
        x,u = x[m],h[m]
        proj = u@self.n.T
        gap = x@self.n.T+self.offset-abs(proj)
        ix = np.flatnonzero(gap.max(axis=1)<r)
        if not len(ix): return
        f = gap[ix].argmax(axis=1)
        m,x,u = m[ix],x[ix],u[ix]
        n = self.n[f]
        tip = x-np.where((proj[ix,f]>=0)[:,None],u,-u)
        dist = gap[ix,f]
        wall = tip-dist[:,None]*n
        edge = np.flatnonzero((wall@self.n.T+self.offset).max(axis=1)>2e-6)
        if len(edge):
            q = np.full(len(edge),np.inf)
            for a,d in self.edges:
                t,w = closest(x[edge],u[edge],a,d)
                ds = dot(t-w,t-w)
                better = ds<q
                ids = edge[better]
                tip[ids],wall[ids],q[better] = t[better],w[better],ds[better]
            dist[edge] = np.sqrt(q)
            n[edge] = (tip[edge]-wall[edge])/dist[edge,None]
        for i in np.flatnonzero(dist<r):
            yield m[i],(r-dist[i],self.label,wall[i]+shift[m[i]],n[i])


def parts_from(parts):
    count = defaultdict(int)
    for o in parts:
        k = o['id']
        if k<60 or k>67: continue
        name = str(k)
        if o['role']=='capped_v':
            count[k]+=1
            name = ('L' if k==60 else 'R') + str(count[k])
        yield Surface(o,name)


def throat(parts):
    """Vertical headroom at the forward edge, with both orbit components in phase."""
    v = next(p.v for p in parts if p.label=='66')
    k = (v[:,2].min()-48.6)/8.325
    beta = np.radians(115)
    amp = np.hypot(2.7*k-1.25*np.sin(beta),1.25*np.cos(beta))
    for side in ('L8','R9'):
        v = next(p.v for p in parts if p.label==side)
        front = v[np.isclose(v[:,1],-24.725)]
        for x in (1.4,5.03):
            top = front[np.isclose(abs(front[:,0]),x),2].max()
            yield round(48.6+k*(-24.725+30)-top-amp,3)


def assess(name,seed,parts):
    with np.load(ROOT/f'traces/screen/{name}__{seed}.npz') as z:
        trace = z['t'].astype(float)
        rows = json.loads(str(z['rows']))
    c = CFG[rows[0]['pill']]
    r,h = c['diameter']/2,(c['length']-c['diameter'])/2
    data = trace[:,2:-8].reshape(len(trace),-1,6)
    # A body contacting any of the three cover panels must cross this search window.
    i,j = np.where((data[:,:,1]>-54)&(data[:,:,1]<0)&(data[:,:,2]>22)&(data[:,:,2]<61))
    center,axis = data[i,j,:3],data[i,j,3:]
    offsets = np.zeros((3,len(i),3))
    offsets[1,:,1:] = trace[i,-8:-6]
    offsets[2,:,1:] = trace[i,-6:-4]
    contacts = [defaultdict(list) for _ in range(3)]
    for p in parts:
        group = 0 if p.group else 1 if int(p.label)>=65 else 2
        for k,v in p.probe(center,axis*h,r,offsets[p.group]):
            contacts[group][k].append(v)
    stair,roof,toe = contacts
    for row in rows:
        worst = None
        counts = defaultdict(int)
        bodies = set()
        tagged = Counter()
        for k in sorted(stair.keys() & roof.keys()):
            t = trace[i[k],0]
            if not row['start_s']<=t<row['end_s']:continue
            pairs = [(a,b) for a,b in product(stair[k],roof[k]) if dot(a[3],b[3])<-.5]
            if not pairs: continue
            a,b = max(pairs,key=lambda p:min(p[0][0],p[1][0]))
            depth = min(a[0],b[0])
            if depth>=DEEP:
                counts['deep']+=1
                bodies.add(j[k])
                counts['toe']+=int(k in toe)
                counts['double']+=int(len(roof[k])>1)
                if len(roof[k])>1:
                    u,v = roof[k][:2]
                    counts['duplicate']+=int(np.linalg.norm(u[2]-v[2])<.0001 and np.linalg.norm(u[3]-v[3])<.0001)
                tagged[a[1]]+=1
                counts['seam']+=int(any(abs(v[2][1]+21.675)<.0001 for v in roof[k]))
            if worst is None or depth>worst[0]:worst = (depth,t,k,a,b)
        out = {key:row[key] for key in ('design','seed','pill','turn','signature','feed_peak_N','feed_ms','peak_mm')}
        out.update(deep_frames=counts['deep'],toe_frames=counts['toe'],two_cover_frames=counts['double'],
                   seam_frames=counts['seam'],duplicate_frames=counts['duplicate'],
                   counts=' '.join(f'{k}={v}'for k,v in sorted(tagged.items())),
                   bodies=' '.join(str(b) for b in sorted(bodies)))
        if worst:
            depth,t,k,a,b = worst
            q = axis[k]
            out.update(time_s=round(t,3),body=j[k],pitch=round(np.degrees(np.arcsin(abs(q[2]))),2),
                       yaw=round(np.degrees(np.arctan2(abs(q[0]),abs(q[1]))),2),
                       tooth=a[1],cover=b[1],tooth_mm=round(a[0],4),cover_mm=round(b[0],4),
                       tooth_xyz=' '.join(map(str,a[2].round(3))),cover_xyz=' '.join(map(str,b[2].round(3))),
                       other_cover=' '.join(v[1] for v in roof[k] if v[1]!=b[1]),
                       both_mm=round(depth,4))
        yield out


def check(seeds=SEEDS):
    groups = {}
    signatures = defaultdict(set)
    for arm in ARMS:
        with np.load(ROOT/f'traces/screen/{arm}__155941.npz') as z:
            parts = list(parts_from(json.loads(str(z['parts']))))
        rows = [r for seed in seeds for r in assess(arm,seed,parts)]
        groups[arm] = rows
        for r in rows: signatures[r['seed']].add(r['signature'])
        print(arm,'inner/outer x L, R',list(throat(parts)))
        print('commands, warnings, deep, both, poses, with toe, with 2 roof panels, at seam, coincident',
              len(rows),sum(r['feed_ms']>=10 for r in rows),sum(bool(r['deep_frames']) for r in rows),
              sum(bool(r['deep_frames']) and r['feed_ms']>=10 for r in rows),
              *[sum(r[k] for r in rows) for k in ('deep_frames','toe_frames','two_cover_frames','seam_frames','duplicate_frames')])
    assert all(len(v)==1 for v in signatures.values())
    return groups


if __name__=='__main__':
    g = check()
    rows = sum(g.values(),[])
    with Path(__file__).with_name('roof_events_261231_1610.csv').open('x',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        w.writeheader()
        w.writerows(rows)

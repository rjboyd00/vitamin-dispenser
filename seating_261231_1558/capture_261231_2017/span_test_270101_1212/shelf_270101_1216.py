"""Static, nominal, rigid-body bounds for an axial plug with a floor and optional side guides."""
from fit_270101_1212 import Catalog, HERE, ROOT, pose, np, json, csv, math, sys
from full_270101_1214 import area
from dataclasses import dataclass

GAP = .20
EPS = .0001
R = 22.
BOTTOM = 12.95
BASE = 14.40
TOP = 21.28
OUT = 4.58
FRONT = -12.20
END = 12.375
# Rounded up by area() after checking the actual chamfers, walls, flare, and full circular cap.
STOCK = area()
BASE_AREA = (3.15 + OUT) * (BASE-BOTTOM)
PLUG = BASE_AREA + 2*OUT*(TOP-BASE) + (OUT+2.)*(21.70-TOP) + 2.*(21.80-21.70)
assert math.hypot(OUT,TOP)<R and math.hypot(2.,21.70)<R
assert 3.15 < BOTTOM-9.595 and OUT < BASE-9.595

@dataclass(frozen=True)
class Cavity:
    span: float
    floor: float
    half: float
    @property
    def mid(self):
        return -END + self.span/2
    def max_volume(self):
        # Start with the entire closed envelope and remove only occupied solids.
        # End clearance, side channels, and headroom over the plug all remain.
        face = -END+self.span
        assert FRONT<face<=END
        filler = 0.
        if self.floor >= BASE:
            filler = BASE_AREA+2*OUT*(self.floor-BASE)
            if self.half<4.8:
                assert OUT-self.half >= .90-1.e-8
                filler += 2*(OUT-self.half)*(TOP-self.floor)
        vol=2*END*STOCK - (END-face)*PLUG - (face-FRONT)*filler
        assert vol>0
        return vol

    def place(self,x,z):
        g=GAP+EPS
        if abs(x).max()>self.half-g:return None
        lo=max(self.floor+g-z.min(),9.595+math.sqrt(2)*g+(abs(x)-z).max())
        hi=(np.sqrt((R-g)**2-x*x)-z).min()
        return (lo+hi)/2 if hi>=lo else None

    def margin(self,p):
        x,y,z=p.T
        return float(min(z.min()-self.floor,self.half-abs(x).max(),R-np.hypot(x,z).max(),
                   (z-abs(x)-9.595).min()/math.sqrt(2),y.min()+END,self.span-END-y.max()))

    def check(self,v,single,pair):
        if single is None:
            assert pair is None
            return
        a=pose(v,self.span,*single[:2],GAP)
        assert self.margin(a+single[2:])>=GAP
        if pair:
            a=pose(v,self.span,*pair[:2],GAP)
            mid=np.array(pair[3:6]);delta=np.array(pair[6:])
            p,q=a+mid-delta/2,a+mid+delta/2
            n=delta/np.linalg.norm(delta)
            assert min(self.margin(p),self.margin(q),(q@n).min()-(p@n).max())>=GAP

    def seek(self,v,blocked):
        # Reproduce the finite orientation set used for the axial-only count.
        g=GAP+EPS
        single=None
        for mode in ('long','edge','cross'):
            for a in (0,90,45,135,15,165,30,150,60,120,75,105):
                r=pose(v,self.span,mode,a,g)
                x,y,z=r.T
                dy=np.ptp(y)
                if dy+2*g>self.span:break
                height=self.place(x,z)
                if height is None:continue
                if single is None:single=(mode,a,0.,self.mid,height)
                if blocked:return single,None
                if 2*dy+3*g<=self.span:
                    return single,(mode,a,'axial',0.,self.mid,height,0.,dy+g,0.)
                t=math.radians(a)
                for kind,s,c in [('stack',0.,1.),('side',1.,0.),('tilted',math.sin(t),math.cos(t))]:
                    if kind=='tilted' and a in (0,90):continue
                    d=np.ptp(s*x+c*z)+g
                    dx,dz=s*d,c*d
                    if abs(x).max()+abs(dx)/2>self.half-g or np.ptp(z)+abs(dz)>R-self.floor-2*g:continue
                    z0=self.place(np.r_[x-dx/2,x+dx/2],np.r_[z-dz/2,z+dz/2])
                    if z0 is not None:
                        return single,(mode,a,kind,0.,self.mid,z0,dx,0.,dz)
        return single,None

def mesh_volume(v,f):
    # Require a single-valued, consistently wound surface on the convex registry proxy.
    edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]).astype('int64')
    codes=np.sort(edges[:,0]*len(v)+edges[:,1])
    assert (np.diff(codes)>0).all()
    assert np.array_equal(codes,np.sort(edges[:,1]*len(v)+edges[:,0]))
    a,b,c=v[f].transpose((1,0,2))
    signed=np.einsum('ij,ij->i',a,np.cross(b,c))/6.
    assert np.abs(signed).sum()-abs(signed.sum())<1.e-4
    return abs(float(signed.sum()))

def sizes(w,h,length):
    span=length+1.2
    floor=max(BOTTOM,math.sqrt(21.8**2-OUT**2)-h-.55)
    if floor<BASE:floor=BOTTOM
    guide=min(4.80,w/2+.525)
    if floor<BASE or OUT-guide<.90:guide=4.80
    return [Cavity(span,BOTTOM,4.80),Cavity(span,floor,4.80),Cavity(span,floor,guide)]

def test(v,vol,cell):
    vmax=cell.max_volume()
    blocked=2*vol > vmax+.01
    single,pair=cell.seek(v,False)
    cell.check(v,single,pair)
    assert not (pair and blocked)
    return dict(vmax=vmax,volume_excludes_two=int(blocked),aligned=int(bool(single and single[:2]==('long',0))),
                single=int(bool(single)),pair=int(bool(pair)),single_and_excluded=int(bool(single and blocked)),
                unresolved_pair=int(bool(single and not pair and not blocked)),
                single_pose=json.dumps(single),pair_pose=json.dumps(pair))

def main():
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    cat=Catalog(extended=True)
    with (HERE/'witnesses_270101_1212.csv').open()as stream: base=list(csv.DictReader(stream))
    assert len(base)==len(cat.rows)
    records=[]
    for i,prior in enumerate(base):
        assert i==int(prior['id'])
        v=cat.vertices(i).astype(float)
        w,h,L=map(float,np.ptp(v,axis=0))
        vol=mesh_volume(v,cat.faces(i))
        assert abs(vol-float(prior['volume']))<.01,(i,vol,prior['volume'])
        c=sizes(w,h,L)
        valid=c[0].span<=2*END
        record=dict(id=i,registry_ids=prior['registry_ids'],shape=prior['shape'],L=L,W=w,T=h,pill_volume=vol,
                    span=c[0].span,valid=int(valid),floor=c[1].floor,half_width=c[2].half,
                    raised=int(valid and c[1].floor>=BASE),guides=int(valid and c[2].half<4.8))
        if valid:
            results={}
            for key,cell in zip(('axial','shelf','guided'),c):
                if cell not in results:results[cell]=test(v,vol,cell)
                record.update({key+'_'+k:value for k,value in results[cell].items()})
            assert record['axial_single']==int(prior['short_single']) and record['axial_pair']==int(prior['short_double'])
            for key in ('single','pair'):
                assert record['axial_'+key]>=record['shelf_'+key]>=record['guided_'+key]
        records.append(record)
    def report(rows):
        out=dict(total=len(rows),valid=sum(r['valid']for r in rows),raised=sum(r['raised']for r in rows),
                 guides=sum(r['guides']for r in rows))
        for k in ('axial','shelf','guided'):
            out[k]={field:sum(r[k+'_'+field]for r in rows if r['valid']) for field in
                    ('single','aligned','pair','volume_excludes_two','single_and_excluded','unresolved_pair')}
        return out
    summary=dict(all=report(records),registry=report([r for r in records if r['registry_ids']]),
                 registry_ids=report([r for r in records for j in r['registry_ids'].split()]))
    print(json.dumps(summary))
    if '--save' in sys.argv:
        with (HERE/'shelf_270101_1216.csv').open('x',newline='')as f:
            w=csv.DictWriter(f,fieldnames=next(r.keys()for r in records if r['valid']));w.writeheader();w.writerows(records)
        with (HERE/'shelf_counts_270101_1216.json').open('x')as f:json.dump(summary,f,indent=2)
if __name__=='__main__': main()


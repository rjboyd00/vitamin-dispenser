"""Interference checks for prescribed rigid poses. Run alongside the generator."""
from end_feed_261229_1615 import *
from itertools import combinations
import sys

def check(parts,against=None):
    pairs=(combinations(parts.items(),2) if against is None else
           ((a,b) for a in parts.items() for b in against.items()))
    for (k,p),(n,q) in pairs:
        if k==n:raise ValueError('Duplicate name '+k)
        a,b=p.bounding_box(),q.bounding_box()
        if any(a[i]>=b[i+3] or b[i]>=a[i+3] for i in range(3)):continue
        common=p^q
        if common.volume()>1e-5:
            raise ValueError(k,n,round(common.volume(),6),common.bounding_box())


def verification():
    h=Head()
    static,rot=h.bolts()
    fixed=static|h.fixed()|{'latch':at_key(MAG_PIN)}
    rot.update(h.rocking())
    shoe=h.shoe()
    check(fixed)
    frames=[]
    for f in np.linspace(0,1,101):
        act=h.moving(f,rot,shoe)
        check(act)
        check(act,fixed)
        # Spring legs and coil form a single wire. Only check them against other parts.
        check(turn_envelope(f),act|fixed)
        frames.append((h.travel(f),act))
    home=fixed|frames[0][1]|{'lock':at_key(LOCK)}
    check(home)
    # Cylindrical bounds on optional O-rings, checked against other moving parts.
    # The elastomer-to-pin stretch itself is not modeled.
    check({'keeper':yrod(LOCK[0],LOCK[1],2.23,13.4,14.5)}, {k:v for k,v in home.items() if k!='lock'})
    keeper={'keeper':yrod(MAG_PIN[0],MAG_PIN[1],2.23,10.1,11.2)}
    check(keeper,{k:v for k,v in fixed.items() if k!='latch'})
    for _,a in frames:check(keeper,a)
    limits=[]
    for s in SAMPLES:
        for n in (2,4):
            m=Magazine(s,n)
            frame=m.cassette()
            check(frame)
            check(frame,home)
            parked=frame|m.insert(m.park)|m.stack(n,m.park)|{'pk':at_key(m.park_pin)}|feed_envelope(m,m.park)
            check(parked)
            check(parked,home|keeper)
            check(parked,{'spare':m.cap(),'latch':fixed['latch']})
            socket={k:v for k,v in home.items() if k!='latch'}
            for t in np.linspace(0,40,41):
                slidein={k:v.translate((0,0,-t)) for k,v in parked.items()}
                check(slidein,socket)
                check(slidein,{'cap':m.cap()})
            lengths=[]
            for z in np.linspace(m.park-.99,-3.76,51):
                train=m.insert(z)|feed_envelope(m,z)
                check(train)
                check(train,frame|home)
                lengths.extend([b-a for a,b in m.gaps(z)])
            if min(lengths)<50.80-.8*(50.80-6.38):raise ValueError('Review spring length')
            for printed in [True,False]:
                full=m.stack(n,printed=printed)
                check(full)
                check(full,frame|home)
                check(m.insert(ROOF-n*s.thick),full)
                # Top moves with the shoe. Hold the next piece under the shoe
                # until the rear edge of the lane clears on closure.
                rest=m.stack(n-1,top=-3.15-(n-1)*s.thick,printed=printed)
                check(rest,frame|fixed)
                for dx,motion in frames:
                    check(motion,frame|rest)
                    x=max(0,dx+BACK+s.length/2)
                    first={'top':full['pill0'].translate((x,0,0))}
                    check(first,frame|fixed|motion)
                    advance=np.clip((x-s.length)/1.8,0,1)*(s.thick-ROOF-3.15)
                    below={'next':full['pill1'].translate((0,0,advance))}
                    check(below,motion|first|frame)
                for z in np.linspace(-3.15,ROOF,31):
                    refeed=m.stack(n-1,top=z-(n-1)*s.thick,printed=printed)
                    check(refeed,home|frame)
            bbox=np.array([v.bounding_box() for v in (home|parked).values()])
            length=[b-a for a,b in m.gaps(m.park)][0]
            force=lambda gap:round(.028*(50.8-gap),3)
            limits.append(dict(sample=s.name,count=n,parked_length_per_spring=round(length,3),
                               full_feed_N=force(m.gaps(ROOF-n*s.thick)[0][1]-m.gaps(ROOF-n*s.thick)[0][0]),
                               last_feed_N=force(m.gaps(ROOF-s.thick)[0][1]-m.gaps(ROOF-s.thick)[0][0]),
                               minimum_mm_with_park_overrun=round(min(lengths),3),
                               parked_envelope_XYZ=(bbox[:,3:].max(0)-bbox[:,:3].min(0)).round(2).tolist()))
            print('Checked',s.name,n,flush=True)
    return dict(method='101 translational and rocker poses, both ideal and printed sample profiles, plus floating spring guides, reload paths, and magazine attachment. Nominal stock hardware envelopes only.',
                limitations='Not a dynamic or fatigue simulation. Nominal centered stacks and prescribed advance. No friction, tolerances, tipping, spring buckling, clip retention, removal under load, or print performance assessed.',
                rotation_deg=round(ANGLE*2,3),stroke_mm=STROKE,
                flex_deg=[THETA,round(THETA+2*ANGLE,2)],spring_max_deg=180,
                interference_over_1e_5_mm3=0,results=limits)


if __name__=='__main__':
    result=verification()
    path=Path('motion_checks_'+datetime.now().strftime('%y%m%d_%H%M')+'.json')
    with path.open('x') as f:json.dump(result,f,indent=2)
    print(path.resolve())

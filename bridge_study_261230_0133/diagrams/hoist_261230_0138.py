"""Render simulator poses at the Y=0 section. Requires the shared figure helpers in this directory."""
from agitators_261230_0133 import (Section,Diagram,clipped,arc,marker,Path,datetime,math,json,
    white,navy,ink,muted,pale,rotor,teal,rust,orange,pill,bronze,edge)
import numpy as np
from scipy.spatial import ConvexHull
ROOT=Path(__file__).resolve().parent
purple='#62589F'
lilac='#CCCAFA'

class Pose(Section):
    def rotor(self,c,angle):
        cut=clipped(c['cut'])
        a=math.atan2(cut[-1][1],cut[-1][0])
        b=math.atan2(cut[0][1],cut[0][0])
        points=[*cut,*arc(22,a,b-2*math.pi,360)]
        p,q=math.cos(angle),math.sin(angle)
        self.draw([(p*x+q*z,p*z-q*x) for x,z in points],rotor,teal)
    def pill(self,world,edge_pairs,col,outline):
        # Intersect the convex mesh with the plane perpendicular to the shaft.
        p,q=world[edge_pairs].transpose(1,0,2)
        mask=p[:,1]*q[:,1]<0
        p,q=p[mask],q[mask]
        hits=p+(q-p)*(p[:,1]/(p[:,1]-q[:,1]))[:,None]
        flat=hits[:,[0,2]]
        assert len(flat)>3
        self.draw(flat[ConvexHull(flat).vertices],col,outline,1.8)

def make(src,dest):
    v=json.loads(src.read_text())
    row=v['row']
    c=v['config']
    tool=c['tools'][1]
    assert row['pill']=='size00' and row['design']=='still.hoist' and row['held_ms']==row['sector_ms']
    assert tool['mu']==.90 and tool['lift']==1.8
    frames={p['ms']:p for p in v['samples']}
    seat,following=row['candidate'],row['follower']
    assert all(frames[t]['bar_contact_N'][str(following)]>.10 for t in [460,680])
    assert str(following) not in frames[840]['bar_contact_N']
    assert row['drops']==1 and row['exits']==str(seat)
    vertices=np.array(v['vertices'])
    triangles=ConvexHull(vertices).simplices
    pairs=np.unique(np.sort(np.concatenate([triangles[:,[i,(i+1)%3]] for i in range(3)])),axis=0)
    d=Diagram.__new__(Diagram)
    d.H=780
    d.__init__(dest)
    d.pdf.setTitle('Grip, lift, and release in one simulated cycle')
    d.box(0,0,d.W,d.H,white)
    d.box(0,0,d.W,91,navy)
    d.box(0,91,d.W,5,rotor)
    d.text(32,58,'Grip, lift, and release',41,True,white)
    d.text(513,57,'Size 00   /   H24 cradle',26,False,'#C5E2E7')
    for x,col,label in [(957,orange,'Brake shoe'),(1191,lilac,'Next capsule'),(1458,pill,'Seated capsule')]:
        d.box(x,33,26,26,col)
        d.text(x+37,56,label,24,True,white)
    specs=[(460,'Grip'),(680,'Lift and hold'),(840,'Release')]
    captions=[
        ['The shoe moves inward by 1.47 mm','and grips the next capsule.'],
        ['The shoe rises 1.81 mm. The center','of the next capsule rises 0.85 mm.'],
        ['The shoe moves back into the wall.','The next capsule rests on the drum.']]
    z0=frames[460]['xyz'][following][2]
    z1=frames[680]['xyz'][following][2]
    assert round(z1-z0,2)==.85 and round(frames[460]['in_mm'],2)==1.47 and round(frames[680]['up_mm'],2)==1.81
    for j,(t,title) in enumerate(specs):
        x=307+593*j
        frame=frames[t]
        marker(d,x-281,147,str(j+1),title)
        d.text(x+281,147,f"{t} ms    /    {abs(math.degrees(frame['drum_rad'])):.0f}°",25,True,muted,'right')
        s=Pose(d,x,170,562,397,32.45,12.5)
        s.frame()
        s.walls(c)
        s.rotor(c,frame['drum_rad'])
        for k,col,outline in [(seat,pill,bronze),(following,lilac,purple)]:
            s.pill(vertices@np.array(frame['rot'][k]).T+frame['xyz'][k],pairs,col,outline)
        gx,_,gz=tool['ends'][:3]
        x1,z=gx-frame['in_mm'],gz+frame['up_mm']
        s.disc(x1,z,tool['radius'],orange,rust)
        if j==0:s.arrow((13,z),(x1+2.5,z),rust,4,15)
        if j==1:s.arrow((x1+4.8,22),(x1+4.8,z+.55),rust,4,15)
        if j==2:s.arrow((x1+2.7,z),(15,z),rust,4,15)
        if j>0:
            pts=[(15*math.sin(a),15*math.cos(a)) for a in np.linspace(-1.08,-.36,42)]
            s.draw(pts,None,white,3.5)
            s.arrow(pts[-1],(-3.1,14.68),white,3.5,14)
        s.end()
        for i,line in enumerate(captions[j]):d.text(x,609+i*33,line,25,False,ink,'center',562)
    d.box(0,672,d.W,108,pale)
    d.text(28,714,'One simulated cycle with no entrance agitator. Times start when the pocket reaches the top. Angles show drum rotation.',24,True,navy)
    d.text(28,753,'Section through the drum center   ·   Seed 6204, turn 1   ·   Shoe friction coefficient 0.90   ·   Only the two lowest capsules are shown.',22,False,muted)
    d.save()

if __name__=='__main__':
    dest=ROOT/f'hoist_sequence_{datetime.now():%y%m%d_%H%M}.pdf'
    if dest.exists():raise FileExistsError(dest)
    make(ROOT/'hoist_poses_261230_0138.json',dest)

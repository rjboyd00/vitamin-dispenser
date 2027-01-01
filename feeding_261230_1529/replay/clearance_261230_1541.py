"""Actual transverse sections and matched loading diagnostics at the peak step contact."""
import csv,json
from pathlib import Path
from datetime import datetime
from PIL import Image,ImageDraw
import cv2,numpy as np
from project_261230_1531 import label,DARK,LINK,LEFT,RIGHT,TEXT,AQUA,BG
HERE=Path(__file__).resolve().parent
F=2
W=1664
H=1376
scale=17
plane=-30.
ztop=52.
def section(v):
    # Convex hull of all edges spanning the cut, including segments between
    # nonadjacent vertices. The extra intersections are inside the convex section.
    points=[]
    for a in v:
        if abs(a[1]-plane)<1e-6:points.append(a[[0,2]])
        for b in v:
            if a[1]<plane<b[1]:
                points.append((a+(b-a)*(plane-a[1])/(b[1]-a[1]))[[0,2]])
    if not points:return None
    return cv2.convexHull(np.array(points,dtype=np.float32)).reshape(-1,2)

class Sheet:
    def __init__(self):
        self.p=Image.new('RGB',(W*F,H*F),BG)
        self.d=ImageDraw.Draw(self.p)
        self.data=np.load(HERE/'peak_261230_1539.npz')
        with (HERE/'contact_history_261230_1539.csv').open() as f:
            self.hist={(int(x['id']),x['source']):x for x in csv.DictReader(f) if x['case']=='free55' and x['window']=='before_first_lip'}
        self.t=self.data['orbit_pose'][0]
        assert np.array_equal(self.data['orbit_pose'][-8:],self.data['free55_pose'][-8:])
        assert self.t==self.data['free55_pose'][0]
        peak=self.data['orbit_loads']
        top=peak[peak[:,4].argmax()]
        self.peak=top[5]
        assert top[0]==3 and top[3]==1
        roof=peak[(peak[:,0]==3)&np.isin(peak[:,2],[65,66])]
        assert len(roof)==2 and np.allclose(roof[0,4:],roof[1,4:])
    def txt(self,x,y,s,n=20,c=TEXT,w='regular',a='lm',lim=None):
        label(self.d,(round(x*F),round(y*F)),s,n*F,c,w,a,None if lim is None else lim*F)
    def box(self,x,y,w,h,c):
        self.d.rectangle((x*F,y*F,(x+w)*F,(y+h)*F),fill=c)
    def fig(self,case,cx):
        meta=json.loads(str(self.data[case+'_meta']))
        frame=self.data[case+'_pose']
        pose=frame[2:-8].reshape(-1,6)
        shift=frame[-8:].reshape(4,2)
        diameter=meta['config']['diameter']
        h=.5*(meta['config']['length']-diameter)
        radius=.5*diameter
        xmin=cx-393
        self.txt(xmin,147,'Original cover' if case=='orbit' else 'Cover raised by 9 mm',27,DARK,'bold')
        self.txt(xmin+786,147,'ORBIT' if case=='orbit' else 'FREE55',18,LINK,'demi','rm')
        y0=177
        panel_w,panel_h=786,521
        s=scale*F
        def pixels(x,z):
            return (round((panel_w*.5+x*scale)*F),round((ztop-z)*s))
        tile=Image.new('RGB',(panel_w*F,panel_h*F),'#344E5D')
        draw=ImageDraw.Draw(tile)
        hardware=np.zeros((panel_h*F,panel_w*F),np.uint8)
        heights={}
        for o in meta['solids']:
            kind=o['role']
            if kind not in ['rail_left','rail_right','outrigger','finger','cover']:continue
            v=np.asarray(o['vertices'])
            if o['move']:v=v+np.r_[0,shift[o['move']-1]]
            q=section(v)
            if q is None:continue
            px=[pixels(x,z) for x,z in q]
            c={'cover':'#9DBBC7','outrigger':'#89A7AD','finger':LEFT if o['move']==1 else RIGHT}.get(kind,'#A2BDC9')
            draw.polygon(px,fill=c)
            draw.line(px+[px[0]],fill='#D4EBEF',width=2*F)
            cv2.fillConvexPoly(hardware,np.asarray(px,np.int32),1)
            if kind=='finger' and o['move']==1:heights['step']=float(q[:,1].max())
            if kind=='cover':heights['cover']=float(q[:,1].min())
        image=np.array(tile)
        # At y=-30 every occupied pixel is tested against the finite 3-D axis.
        xx=(np.arange(image.shape[1])[None,:]/F-panel_w*.5)/scale
        zz=ztop-np.arange(image.shape[0])[:,None]/s
        colors={3:np.array([255,189,65]),7:np.array([76,226,203])}
        inside={}
        for i,v in enumerate(pose):
            if abs(v[1]-plane)>radius+abs(v[4])*h:continue
            dx=xx-v[0];dy=plane-v[1];dz=zz-v[2]
            t=np.clip(dx*v[3]+dy*v[4]+dz*v[5],-h,h)
            dist=(dx-t*v[3])**2+(dy-t*v[4])**2+(dz-t*v[5])**2
            mask=dist<=radius*radius
            if not mask.any():continue
            inside[i]=mask
            color=colors.get(i,np.array([230,242,243]))
            image[mask]=color
            image[mask&(dist>=(radius-.13)**2)]=[255,246,224]
            image[mask&(hardware>0)]=[184,48,58]
        assert sorted(inside)==([3] if case=='orbit' else [3,7,15])
        tile=Image.fromarray(image)
        draw=ImageDraw.Draw(tile)
        for i,mask in inside.items():
            yy,xx=np.where(mask)
            label(draw,(xx.mean(),yy.mean()),str(i),23*F,DARK,'bold','mm')
        # Extension lines run from the upper outside corner of the left step.
        z1=heights['step'];z2=heights['cover']
        d=z2-z1
        assert abs(d-(6.144+(9 if case=='free55' else 0)))<1e-4
        xdim=-15.05
        for z,sign in [(z2,-1),(z1,1)]:
            x,y=pixels(xdim,z)
            draw.line([pixels(xdim-.5,z),pixels(-9.45,z)],fill='white',width=2*F)
            draw.ellipse((pixels(-9.45,z)[0]-5*F,y-5*F,pixels(-9.45,z)[0]+5*F,y+5*F),fill=DARK,outline='white',width=2*F)
            draw.polygon([(x,y),(x-5*F,y-sign*11*F),(x+5*F,y-sign*11*F)],fill='white')
        draw.line([pixels(xdim,z1),pixels(xdim,z2)],fill='white',width=2*F)
        xm,ym=pixels(xdim,(z1+z2)*.5)
        draw.rounded_rectangle((xm-60*F,ym-18*F,xm+60*F,ym+18*F),radius=5*F,fill='#873328' if case=='orbit' else '#006A63')
        label(draw,(xm,ym),f'{d:.2f} mm',18*F,'white','bold','mm')
        for x,z,name,c in [(-6.,23.3,'Left half','white'),(5.8,23.0,'Right half','white'),(0.,50.3,'Fixed cover',DARK)]:
            label(draw,pixels(x,z),name,16*F,c,'demi','mm')
        self.p.paste(tile,(xmin*F,y0*F))
        lines=(['Capsule 3 spans the channel. Its left end is trapped.','Dark red marks numerical overlap. The largest step contact','overlapped by %.2f mm, so its predicted force is unreliable.'%self.peak] if case=='orbit' else
               ['The same capsule is now tilted under the higher cover.','The two deliveries were capsules 6 and 7. The five steps','and their circular drive were unchanged.'])
        for j,line in enumerate(lines):self.txt(xmin,731+30*j,line,21,DARK if j==0 else TEXT,'demi' if j==0 else 'regular',lim=782)
    def save(self):
        self.box(0,0,W,108,DARK)
        self.txt(28,35,'The cover can trap a capsule against a rising tooth',34,'white','bold')
        self.txt(28,79,f'Cross section 17.3 mm upstream of the lip   /   Time {self.t:.4f} s   /   Capsule diameter 8.34 mm   /   Same pile and drive phase',20,'#C5DEE0','demi')
        self.txt(W-28,35,'SIMULATED CONTACTS',18,'#A8EAE1','bold','rm')
        self.fig('orbit',421)
        self.fig('free55',1243)
        self.box(28,821,W-56,2,'#CCDADD')
        self.txt(28,862,'Did the steps carry the two capsules uphill?',29,DARK,'bold')
        self.txt(28,906,'Both received brief upward pushes. Other capsules supplied most of their upward contact impulse before reaching the lip.',21,TEXT,'regular',lim=W-56)
        self.txt(28,937,'The moving steps contacted capsule 0 for over three seconds, yet it never reached the lip in these two turns.',21,TEXT)
        titles=['Raised cover','Steps touched','Steps pushed up','Other pills pushed up','Steps pushed forward','Center reached lip']
        xx=[47,470,725,1034,1338,W-44]
        for j,i in enumerate([None,6,7,0]):
            y=961+50*j
            self.box(28,y,W-56,50,DARK if not j else '#DFEFEE' if j%2 else '#EEF3F4')
            if i is None:cells=titles
            else:
                a=self.hist[i,'steps'];b=self.hist[i,'other_capsules']
                tp=float(a['lip_s'])
                net=float(a['forward_mNs'])-float(a['backward_mNs'])
                cells=[f'Capsule {i}',f"{float(a['contact_ms']):,.2f} ms",f"{float(a['upward_mNs']):.3f} mN·s",f"{float(b['upward_mNs']):.3f} mN·s",f"{net:+.3f} mN·s",f'{tp:.3f} s' if tp else 'Never']
            for k,(x,s) in enumerate(zip(xx,cells)):
                self.txt(x,y+25,s,19,'white' if j==0 else DARK,'demi' if not j or not k else 'regular','rm' if k else 'lm')
        self.txt(28,1196,'Upward columns sum positive vertical contact impulse. Forward impulse is signed, so a negative number means the steps resisted feed overall.',18,LINK)
        self.txt(28,1227,'Each window starts at release of the pile and ends at first center crossing or the replay end. One millinewton second (mN·s) is a unit of impulse.',18,LINK)
        self.txt(28,1274,'The lower cover has a seam here. The solver counted two coincident reactions, making its force estimate especially uncertain.',20,'#8D341D','demi')
        self.txt(28,1320,'BK1    /    Seed 120606    /    12.5 µs step    /    Selected example',19,TEXT,'demi')
        self.txt(W-28,1320,'Local vertical clearance at the outer edge of the left tooth, measured in the frame of the device.',17,LINK,'regular','rm')
        target=HERE/datetime.now().strftime('clearance_%y%m%d_%H%M.png')
        if target.exists():raise FileExistsError(target)
        self.p.resize((W,H),Image.Resampling.LANCZOS).save(target)
        print(target)
if __name__=='__main__':Sheet().save()

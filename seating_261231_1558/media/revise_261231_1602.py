from pathlib import Path
file=Path('render_261231_1559.py')
a=file.read_text().replace('import os','import os\nfrom datetime import datetime\nfrom functools import partial')
a=a.replace("            full=data['t']","            full=data['t']\n            self.slide=data['slide'] if 'slide' in data else None")
a=a.replace("        self.t=full[indexes]",'''        self.t=full[indexes]
        if self.slide is not None:
            assert len(self.slide)==len(full) and np.isfinite(self.slide).all()
            self.slide=self.slide[indexes]
        elif any(p['move'] in (5,6) for p in self.parts):raise ValueError('Missing support travel')''')
a=a.replace("        self.ends=bodies", "        self.bodies=bodies\n        self.ends=bodies")
a=a.replace('((10,85,226,308),(163,251),1.69),((246,85,512,308),(362,307),7.25)', '((7,85,186,308),(141,251),1.69),((346,85,415,308),(280,298),6.75)')
a=a.replace("        self.labels=[self.footer(i,r) for i,r in enumerate(rec.rows)]",'''        self.slice=EndView(rec,self.rotor)
        self.labels={}
        self.closed=[r['closure_s'] for r in rec.rows]
        self.elapsed=rec.t[:,0]
        self.guarded=np.degrees(rec.t[:,1])-360*rec.turns>=45''')
a=a.replace("            self.colors.append({int(r.get('front_id',r['seat'])):(gold,brown),int(r['other_n']):(mint,teal)})","            self.colors.append({int(r['seat']):(gold,brown),int(r['other_n']):(mint,teal)} if r['seat']>=0 else {})")
a=a.replace("        text(d,13,70,'BOTTLE   /   SIDE VIEW',13,navy)","        text(d,10,70,'BOTTLE  /  SIDE VIEW',13,navy)\n        text(d,206,70,'DRUM  /  END CUT',13,navy)")
a=a.replace("        text(d,247,70,'DRUM ENTRANCE',13,navy)","        text(d,349,70,'DRUM ENTRANCE',13,navy)")
a=a.replace("text(d,426,70,'Feed  →',13,steel)","text(d,480,70,'Feed  →',13,steel)")
a=a.replace("text(d,549,70,'⁝   Lip',13,navy)","d.line((626,63,626,68),fill=navy,width=1)\n        d.line((626,71,626,76),fill=navy,width=1)\n        text(d,634,70,'Lip',13,navy)")
a=a.replace("text(d,632,70,'Rails',13,steel)","text(d,669,70,'Rails',13,steel)")
a=a.replace('(672,70,697,70)','(710,70,728,70)').replace('(706,70,731,70)','(735,70,753,70)')
a=a.replace("        return np.asarray(im).copy()",'''        text(d,210,353,'Center section',13,navy)
        if not self.slice.has_support:
            text(d,210,376,'No supports',14,steel)
        return np.asarray(im).copy()''')
a=a.replace("    def footer(self,i,r):","    def footer(self,i,phase):\n        r=self.rec.rows[i]")
a=a[:a.index("        outcome=r['status']")]+'''        status = ['Loading','Closing','Turning','Stalled' if r['status']=='stall' else 'Complete'][phase]
        text(d,12,16,f"Turn {i+1} of {r['cycles']}   /   {status}",16,white if status!='Stalled' else coral,210)
        if phase==0:
            text(d,230,16,'Awaiting closure',16,pale)
            text(d,12,44,'The dashed line marks the lip at the entrance to the drum pocket.',15,white)
        elif seat<0:
            text(d,230,16,'No capsule fully seated',16,pale)
            text(d,12,44,'Follower clearance is only scored when one capsule is fully seated at closing.',15,white)
        else:
            text(d,230,16,f"Seated #{lead}  ·  {float(r['seat_deg']):.1f}°",16,gold,195)
            text(d,432,16,f"Next at close  #{other}" if other>=0 else 'No next capsule',16,sea,183)
            g0=r['gap0'];gm=r['gapmin'];gd=r['guard_deg']
            msg=f"Lip gap {g0:+.1f} mm at close" if other>=0 else 'No follower'
            if phase>=2 and other>=0:
                hit='yes' if int(r['other_hit']) else 'no'
                msg+=f"   /   minimum {gm:+.1f} mm to {gd:.0f}°   /   other rotor contact {hit}"
            if 'settled_ms' in r:
                msg+=f"   /   settled {r['settled_ms']:.0f} ms"
            text(d,12,44,msg,15,white,746)
        text(d,12,68,'Positive gap = behind lip. The drum is cut away. Capsules can overlap in projection.',14,pale,730,False)
        return np.asarray(image)
    def draw(self,k):
        i=int(self.rec.turns[k])
        im=self.back.copy()
        time_s,angle=self.rec.t[k,:2]
        ended=k==len(self.rec.t)-1
        phase=3 if ended else 0 if time_s<self.closed[i] else 2 if self.guarded[k] else 1
        if (i,phase) not in self.labels:self.labels[i,phase]=self.footer(i,phase)
        im[398:]=self.labels[i,phase]
        cv2.putText(im,f'{time_s:5.2f} s',(641,33),cv2.FONT_HERSHEY_SIMPLEX,.65,white,1,AA)
        cv2.putText(im,f'Out  {self.rec.exits[k]}',(652,421),cv2.FONT_HERSHEY_SIMPLEX,.56,white,1,AA)
        colors=self.colors[i] if phase else {}
        order=sorted(self.rec.orders[k],key=lambda x:x in colors)
        for view in self.views:view.draw(im,k,order,colors)
        self.slice.draw(im,k,order,colors)
        return im

'''+a[a.index('def encode('):]
a=a.replace("crf=24,preset='superfast'","crf=30,preset='veryfast'")
a=a.replace("    work=dest.with_suffix('.part')","    work=dest.with_suffix(f'.{os.getpid()}.part')")
a=a.replace("def render(path):return encode(path,MEDIA/path.relative_to(TRACES).with_suffix('.mp4'))",'''def render(path,stamp,crf):
    folder=MEDIA/path.parent.relative_to(TRACES)
    old=list(folder.glob(path.stem+'_??????_????.mp4'))
    if old:return (str(old[0]),0,0,0)
    return encode(path,folder/(path.stem+'_'+stamp+'.mp4'),crf)''')
a=a.replace("    p.add_argument('--limit',type=int)","    p.add_argument('--limit',type=int)\n    p.add_argument('--stamp',default=datetime.now().strftime('%y%m%d_%H%M'))\n    p.add_argument('--crf',type=int,default=30)")
a=a.replace("    paths=set()", "    datetime.strptime(args.stamp,'%y%m%d_%H%M')\n    paths=set()")
a=a.replace("pool.map(render,paths)", "pool.map(partial(render,stamp=args.stamp,crf=args.crf),paths)")
s="""class EndView:
    # X-Z plane at the center of the pocket. Sample spheres along the capsule axis and
    # intersect those spheres with y = 0. Their convex hull approximates the cut surface.
    def __init__(self,rec,rotor):
        self.rec=rec
        self.s=5.5
        self.origin=np.array([68,241])
        self.step=np.array([self.s,-self.s])
        self.base=np.full((253,137,3),paper,np.uint8)
        self.rotor=rotor.pieces
        self.support=[]
        for part in rec.parts:
            v=np.array(part['vertices'])
            move=int(part['move'])
            if not (v[:,1].min()<=0<=v[:,1].max()):continue
            q=contour(v[:,[0,2]])*self.step+self.origin
            if part['role'] in ('support_left','support_right'):
                self.support.append((move,q))
            elif part['role'].startswith(('throat_left','throat_right','throat_flare','throat_land','bore_')):
                panel(self.base,px(q),pale,steel)
        self.has_support=bool(self.support)
        r=rec.pack['diameter']/2
        h=rec.pack['length']/2-r
        # Only candidates within one capsule radius of the central plane can intersect it.
        b=rec.bodies
        rows,ids=np.nonzero((np.abs(b[:,:,1])<=r+h*np.abs(b[:,:,4]))&(b[:,:,2]>-10)&(b[:,:,2]<56))
        at=b[rows,ids]
        self.cuts=[{} for _ in range(len(rec.t))]
        u=at[:,None,:3]+at[:,None,3:]*np.linspace(-h,h,21)[None,:,None]
        radii=np.sqrt(np.maximum(0,r*r-u[:,:,1]**2))
        theta=np.arange(24)*np.pi/12
        circle=np.array([np.cos(theta),np.sin(theta)]).T
        for k,i,xyz,rad in zip(rows,ids,u,radii):
            valid=rad>0
            if valid.any():
                points=xyz[valid][:,None,[0,2]]+rad[valid,None,None]*circle
                self.cuts[k][i]=px(contour(points.reshape(-1,2))*self.step+self.origin)
    def draw(self,im,k,order,colors):
        view=im[85:338,201:338]
        view[:]=self.base
        angle=self.rec.t[k,1];c,s=np.cos(angle),np.sin(angle)
        transform=np.array([[c,s],[s,-c]])*self.s
        for q in self.rotor:cv2.fillConvexPoly(view,px(q@transform+self.origin),steel,AA)
        for m,q in self.support:
            dx=(1 if m==5 else -1)*self.rec.slide[k]*self.s if m in (5,6) else 0.
            panel(view,px(q+[dx,0]),violet,navy)
        if self.has_support:
            label=f'Slide {self.rec.slide[k]:.1f} mm' if self.rec.slide is not None else 'Fixed'
            cv2.putText(im,label,(210,381),cv2.FONT_HERSHEY_SIMPLEX,.43,navy,1,AA)
        for i,cut in self.cuts[k].items():
            fc,ec=colors.get(i,(gray,steel))
            panel(view,cut,fc,ec)

"""
a=a.replace('class Film:',s+'class Film:')
file.write_text(a)

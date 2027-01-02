"""Orthographic Z-buffer renders of the two STEP assembly objects. The views hide obstructing components."""
from station_270101_1621 import *
sys.path.insert(0,str(COUPON))
from section_270101_1606 import unit,draw_faces,Image,ImageDraw,ImageFont
from functools import lru_cache
def facets(s):
    v,f=s.tessellate(.025,.11)
    return np.asarray([p.toTuple()for p in v])[f]
def projection(cam):
    ez=unit(cam);ex=unit(np.cross([0.,0.,1.],ez))
    return np.vstack((ex,-np.cross(ez,ex),ez))
def render(items,cam,w,h,center=None,scale=None):
    matrix=projection(cam)
    faces=[(facets(item.shape),item.color)for item in items]
    cloud=np.concatenate([v.reshape(-1,3) for v,c in faces])@matrix.T
    span=np.ptp(cloud,axis=0)
    mid=cloud.min(axis=0)+.5*span if center is None else np.array(center)@matrix.T
    scale=scale or min((w-8)/span[0],(h-8)/span[1])
    depth=np.full((2*h,2*w),-1.e12);pix=np.full((2*h,2*w,3),255,np.uint8)
    for tris,c in faces:
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        normals/=np.maximum(1.e-9,np.linalg.norm(normals,axis=1)[:,None])
        shade=.58+.51*np.maximum(0,normals@unit([.05,-.4,.87]))+.07*abs(normals[:,2])
        colors=np.clip(shade[:,None]*np.frombuffer(bytes.fromhex(c),np.uint8)[None,:],0,255).astype(np.uint8)
        draw_faces((tris@matrix.T-mid)*scale*2+[w,h,0],colors,depth,pix)
    return Image.fromarray(pix),lambda xyz:(np.array(xyz)@matrix.T-mid)[:2]*scale+[w/2,h/2]
navy='#143449';muted='#446371';teal='#006D69';orange='#AB4B10';purple='#69509B'
def diagram():
    slide=Station();drum=Station(True)
    img=Image.new('RGB',(3520,2560),'#EDF2F3');d=ImageDraw.Draw(img)
    def pt(v):return tuple(round(z*2)for z in v)
    def label(x,y,t,h=19,ink=navy,bold=False,anchor='lm'):
        ft=ImageFont.truetype('Arial Bold.ttf' if bold else 'Arial.ttf',2*h)
        xy=pt((x,y));box=d.textbbox(xy,t,font=ft,anchor=anchor)
        assert min(box)>=0 and box[2]<=img.width and box[3]<=img.height,(t,box)
        d.text(xy,t,font=ft,fill=ink,anchor=anchor)
    def line(pts,c=muted,w=1.4):d.line([pt(p)for p in pts],fill=c,width=round(2*w))
    def panel(x1,y1,x2,y2):d.rounded_rectangle(pt((x1,y1,x2,y2)),radius=27,fill='white')
    def picture(items,camera,x,y,w,h,**kw):
        rgb,project=render(items,camera,w,h,**kw)
        img.paste(rgb,pt((x,y)))
        return lambda point: project(point)+[x,y]
    label(38,41,'VITAMIN DISPENSER     /     BENCH PROTOTYPE',20,teal,True)
    label(36,96,'One feed path, two release mechanisms',41,navy,True)
    label(1722,45,'LAYOUT STUDY     •     MILLIMETRES',18,muted,True,'rm')
    label(1722,95,'Fit and motion still require bench tests',20,muted,False,'rm')
    panel(28,145,855,1197)
    label(54,181,'01     Bench station',25,navy,True)
    label(54,218,'160 wide  ×  210 deep  ×  343 high, including the example bottle',20,muted)
    # Show the mechanisms through the shell. Keep the physical parts on the far side.
    main=[p for p in slide.parts if p.group not in ('shield','body','gate','optics') and
          p.key not in ('mount_1','stanchion_1','cross_support_1')]
    screen=picture(main,[1,.40,.42],143,253,612,873)
    def call(text,xyz,x,y,direction,c=navy):
        xx,yy=screen(xyz)
        line([(xx,yy),(x+direction*9,y)],c,1.4)
        d.ellipse(pt((xx-4,yy-4,xx+4,yy+4)),fill=c)
        label(x,y,text,18,c,True,'rm' if direction==1 else 'lm')
    call('Bottle',(-5,-56.6,185),177,342,1,teal)
    call('32.4 bore',(0,-56.6,103),165,483,1)
    call('Stair drive',(40,-56.6,-18),145,825,1)
    call('Pico H bay',(-64,-59,35),560,400,-1,teal)
    call('Jaw servo',(-50,0,24),569,498,-1,purple)
    call('Guard switch',(-70,74,70),703,454,-1,orange)
    call('Slide drive',(0,55,16),667,687,-1)
    call('Locked cup',(19,12,-44),688,860,-1,teal)
    call('Load cell',(4,0,-78),698,933,-1)
    label(53,1160,'Guard panels, housing, and one post hidden to reveal the mechanism.',18,muted)
    panel(876,145,1732,521)
    label(902,181,'02     Opposed stairs and holdback',25,navy,True)
    feed=[p for p in slide.parts if p.group in ('left','right','wings','jaw','slide','ramp','spine','motor')and p.key not in ('ref_geom_22','ref_geom_23','stair_motor','stair_gearbox')]
    picture(feed,[1,.20,.58],893,201,475,295)
    label(1385,237,'12 mm throat',20,teal,True)
    label(1385,268,'Paired hopper wings',19,muted)
    label(1385,318,'Offset V rails',20,teal,True)
    label(1385,349,'180° phase difference',19,muted)
    label(1385,379,'2.70 × 1.25 mm half-strokes',19,muted)
    label(1385,429,'Holdback jaws',20,purple,True)
    label(1385,460,'3.30 mm nominal closed gap',19,muted)
    panel(876,539,1732,876)
    label(902,576,'03     Choose one release assembly',25,navy,True)
    picture([p for p in slide.parts if p.group=='slide'],[1,-.56,1.35],903,614,362,172)
    picture([p for p in drum.parts if p.group=='rotor'],[1,-.65,1.17],1313,604,364,189)
    label(1084,812,'Stationary pocket',21,teal,True,'mm')
    label(1084,846,'16.355 mm pull',19,muted,False,'mm')
    label(1495,812,'Retained insert',21,teal,True,'mm')
    label(1495,846,'44 mm drum, 17.70 mm V',19,muted,False,'mm')
    panel(876,894,1732,1197)
    label(902,932,'04     Catch, verify, then unlock by hand',25,navy,True)
    take=[p for p in slide.parts if p.group in ('cup','scale','collar','roof','ir') and p.key!='catch_spill_pan']
    picture(take,[1,-.69,.56],907,955,354,226)
    label(1292,984,'Fixed rim and lid',20,teal,True)
    label(1292,1014,'Two optical paths below the outlet',18,muted)
    label(1292,1059,'23 mm cup with locking slide',20,teal,True)
    label(1292,1090,'Weighing pan isolated from housing',18,muted)
    label(1292,1134,'TAL221 and HX711 space',20,teal,True)
    label(1292,1163,'The weighing module needs calibration.',18,muted)
    label(36,1238,'Planning envelopes include the bottle, drive packages, linkages, frame, sensor mounts, and electronics. Individual fit parts have separate print files.',19,navy)
    return img.resize((1760,1280),Image.Resampling.LANCZOS)
if __name__=='__main__':
    image=diagram()
    with (ROOT/'station_270101_1624.png').open('xb')as f:image.save(f,format='PNG')

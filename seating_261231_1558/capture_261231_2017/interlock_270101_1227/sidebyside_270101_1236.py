"""End and plan projections of the two exiting meshes at 1.10 and 1.48 s."""
from pathlib import Path
import gzip,json,sys,math
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'throat_270101_1212'))
from drum_270101_1213 import *
import drum_270101_1213 as B
D=Path(__file__).resolve().parent
a=json.load(gzip.open(D/'oval_6250_270101_1235.json.gz'))
parts={p['id']:p for p in a['parts']}
pills={p['b']:p['id']for p in parts.values()if p['b']>=7}
amber='#f9bc4d';blue='#61adf1';amberdark='#875415';bluedark='#155d96';pale='#e8f0f2';teal='#00736c'
def verts(k,j):
    z=parts[j];p=np.array(a['frames'][k][z['b']]);return np.array(z['v'])@Rotation.from_quat(p[[4,5,6,3]]).as_matrix().T+p[:3]
def oval(k,b):return verts(k,pills[b])
def gap(k):return a['ev'][k][1]
assert a['meta']['turn']==148 and a['meta']['beam_turn']==0
assert abs(a['pocket'][0]-15.48)<.001 and abs(a['pocket'][1]*2-9.60)<.001
for b in (8,9):
    v=oval(148,b)
    assert v[:,2].max()<22 and np.linalg.norm(v[:,[0,2]],axis=1).max()>22.05
    assert abs(v[:,2].min()-a['pocket'][2])<.001
    print(b,v.min(0),v.max(0),np.linalg.norm(v[:,[0,2]],axis=1).max())
assert oval(148,9)[:,0].max()<0<oval(148,8)[:,0].min()
def tick(x,y,w,s):
    d.line((x-w/2,y,x+w/2,y),ink,2)
    for j in [-1,1]:d.line((x+j*w/2,y-7,x+j*w/2,y+7),ink,2)
    text(x,y+25,s,18,ink,True,'mm')
def end(k,l):
    tile=Image.new('RGB',(532,482),pale);B.draw=ImageDraw.Draw(tile)
    def proj(v):return outline(v[:,[0,2]]*[27,-27]+[266,836])
    for j,p in parts.items():
        b=p['b']
        if b==4 and p['kind']!=5 and j!=120:poly(proj(verts(k,j)), '#22a58f'if j==121 else ink)
        if j in(24,25,26,50,51,52):poly(proj(verts(k,j)),'#b7cbd7')
    for b,col in [(9,amber),(8,blue)]:poly(proj(oval(k,b)),col,ink,2)
    for j,p in parts.items():
        if p['b']in (5,6):poly(proj(verts(k,j)),gate,'#5a3184',2)
    # Actual single axial optical path appears as a point down its axis.
    x=266+a['meta']['dx']*27;y=836-27*(22.4+a['meta']['dz'])
    B.draw.ellipse((x-6,y-6,x+6,y+6),fill='#f9f9ef',outline='#a53d3e',width=4)
    if k==148:
        B.draw.line((x+6,y,x+36,y,x+85,100),fill='#a53d3e',width=2)
        text(358,107,'Beam',19,'#9a3031')
    else:
        text(94,79,'Follower',19,bluedark)
        B.draw.line((169,91,210,112),fill=bluedark,width=2)
    img.paste(tile,(l,250));B.draw=d
    tick(l+266,752,27*gap(k),f'{gap(k):.2f} mm actual jaw gap')
def top():
    l=1167;cx=1412;s=27
    x0=cx-4.8*s;x1=cx+4.8*s;low=696;high=low-15.48*s
    d.rectangle((l,250,1698,731),fill=pale)
    d.rectangle((x0-20,250,x1+20,731),fill=ink)
    d.rectangle((x0,250,x1,low),fill='#22a58f')
    d.rectangle((x0,high,x1,low),fill='#e0f8f4')
    for b,col in [(9,amber),(8,blue)]:
        v=oval(148,b);poly(outline(v[:,[0,1]]*[s,-s]+[cx,low-12.375*s]),col,ink,2)
    x=x1+42;d.line((x,high,x,low),ink,2)
    for y in [high,low]:d.line((x-8,y,x+8,y),ink,2)
    text(x+14,(high+low)/2-12,'15.48',19)
    text(x+14,(high+low)/2+12,'mm',17,gray)
    tick(cx,752,9.6*s,'9.60 mm pocket width')
img=Image.new('RGB',(1736,1046),bg);B.draw=d=ImageDraw.Draw(img)
text(39,34,'OVAL 7962   /   FIVE-TABLET START   /   REPEAT 3   /   62.5 µs STEP   /   SIMULATED CUTAWAY',18,teal)
text(37,91,'How two ovals fit beneath closed jaws',43)
text(39,139,'Both ovals turned onto their edges. Two thicknesses span 9.32 mm inside a slot 9.60 mm wide.',23,gray,False)
for x,label,subtitle in [(37,'1.10 s   /   First turn denied','End view  •  Blue waits over the first tablet.'),(602,'1.48 s   /   Turn allowed','End view  •  Both are now below the beam.'),(1167,'1.48 s   /   Inside the slot','Top view  •  Jaws hidden to reveal both tablets.')]:
    text(x,192,label,25)
    text(x,226,subtitle,19,gray,False)
end(110,37);end(148,602);top()
text(39,830,'The jaws reopened. Blue reached the floor at about 1.35 s and exited first at 2.192 s. Gold followed 37 ms later.',22)
text(39,866,'The second gate and beam checks passed. Both tablets extended slightly beyond the 22 mm drum radius, so neither qualified as seated.',20,gray,False)
d.rectangle((0,904,1736,1046),fill=ink)
text(38,939,'The double depended on the time step. With 125 and 31.25 µs steps, one tablet exited and the pocket check failed.',22,'white')
text(38,981,'The 62.5 µs replay also raised a 0.270 mm overlap warning early in the feed. Views show the two exiting tablets only.',18,'#d4e4ed',False)
text(38,1015,'Tablet model 14.28 × 5.72 × 4.66 mm   /   Purple jaws   /   Red ring marks the sensing beam   /   Green shelf   /   Signal controller',17,'#d4e4ed',False)
img.save(D/'oval_double_270101_1236.png')

from film_270101_1147 import *
source=root/'change_270101_1153'
cases=json.loads(next(source.glob('changes*json')).read_text())
labels=['Unchanged','No roller contact','No pad contact','Remove left guide','Remove right guide','Lower track friction','Lower wall friction','Lower track and wall friction']
for x,name in zip(cases,labels,strict=True):x['label']=name
def episode(x):
    path=source/x['file']
    with gzip.open(path.with_suffix('.json.gz'),'rt')as f:r=json.load(f)
    # Look through the removed side for each side-specific intervention.
    back=x['action']=='omit_left'
    if back:
        r['geoms']=[dict(g,name='visible' if g['b']==4 and 'guide' in g['name'] else g['name']) for g in r['geoms']]
    v=View(r,az=169 if back else 10,el=47,center=(0,16,14),span=95)
    bg=Image.new('RGB',(960,540),bgcolor);d=ImageDraw.Draw(bg)
    text(d,29,26,'CONTACT TEST     /     SAME FIRST 2.650 SECONDS',14,teal,True)
    text(d,29,54,x['label'],25,ink,True)
    text(d,930,26,'MODEL 9013     /     SEED 521',14,dim,True,'rm')
    text(d,930,54,'Mirrored view' if back else 'After the change  •  0.05× speed',17,dim,False,'rm')
    d.rectangle((0,477,960,540),fill=ink)
    text(d,30,508,'Result',18,'#bcd1da')
    result={'strict':'One confirmed','guide':'Stalled in guide','pocket_without_trigger':'Reached pocket area without a trigger'}[x['outcome']]
    text(d,104,508,result,18,'#7ce3cd' if x['confirmed'] else '#ffbf86',True)
    proc=raw(path)
    try:
        for k in range(150):
            ms=min(r['frames'][-1][0],round(k*2.5/5)*5)
            frame=bg.copy()
            tile=v.frame(ms,944,394,1,7)
            if back:tile=tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            composite(frame,tile,8,78,0)
            pen=ImageDraw.Draw(frame)
            text(pen,930,508,f'+ {ms} ms',20,'white',True,'rm')
            pen.rectangle((0,475,int(959*k/149),478),fill='#04a19c')
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':
    with get_context('spawn').Pool(4)as pool:pool.map(episode,cases)
    (source/'labels_270101_1153.json').write_text(json.dumps(cases,indent=1))


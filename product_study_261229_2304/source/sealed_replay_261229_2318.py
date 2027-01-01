"""Reproduce sealed fill 2402 and save the paired first turn. Run from the study root.

python source/sealed_replay_261229_2318.py
In separate simulation and display environments, run the first command
with --capture-only. Then pass the resulting sealedfilm directory to
this script in the display environment.
The rendering dependencies and cutaway conventions are in product_replay_261229_2308.py.
"""
import csv
import sys
from pathlib import Path
import json
from profiles_261229_2304 import ROOT

SEED=2402
PILL='far5'


def first_turn(folder,design):
    with next(folder.glob('cycles_*.csv')).open() as file:
        row, = [r for r in csv.DictReader(file) if r['pill']==PILL and int(r['seed'])==SEED
                and r['turn']=='1' and r['design']==design]
    for key in ('batch_limit_samples','batch_samples'):
        row.pop(key)
    return row


def capture():
    from closed_261229_2317 import sealed, bare, model, run
    return run(sealed([[bare(PILL),model(PILL,'edge')]]),[SEED],1,'sealedfilm',cores=1,cap=True)


def check(folder):
    archive=ROOT/'results'/'closedmatrix_261229_2317'
    for design,n in [('bare',0),('edge',1)]:
        row=first_turn(folder,design)
        print(design,row['status'],row['drops'],row['pinch_ms'],row['chute_txyz'],flush=True)
        assert row['status']=='complete' and int(row['drops'])==n and int(row['pinch_ms'])<10
        chute=json.loads(row['chute_txyz'])
        assert set(chute)==set(row['exits'].split()) and len(chute)==n
        for t,x,y,z in chute.values():
            assert 0<t<=float(row['end']) and abs(x)<=7 and abs(y)<=15.2 and -31<=z<-29
        if not list(archive.glob('cycles_*.csv')):
            print('Awaiting batch CSV.',flush=True)
            continue
        old=first_turn(archive,design)
        if old!=row:
            raise AssertionError({k:(old.get(k),row.get(k)) for k in old.keys()|row.keys() if old.get(k)!=row.get(k)})
        print(design,'matches archived first turn across',len(old),'fields.',flush=True)


def render(folder):
    from product_replay_261229_2308 import Board,Run,W,H,Geometry,sh
    from PIL import Image
    import cv2
    import math

    class Covers(Board):
        def label(self,x,y,text,*args,**kwargs):
            text={'Bare':'Flat covers','On-edge pocket and guides':'Tapered covers',
                  'Inlet guides':'Cover tapers'}.get(text,text)
            super().label(x,y,text,*args,**kwargs)

    runs=[Run(next(folder.glob(f'{PILL}_{key}_s{SEED}_*.npz'))) for key in ('bare','edge')]
    # In the front view, retain the two ledges that close the bottle shoulders.
    shoulders=Geometry()
    for lo,hi in [(-31,-14),(14,31)]:
        shoulders.extrude(sh.box(lo,52,hi,56),-15.2,15.2,(77,108,129),True)
    for run in runs:
        run.cam.paint(shoulders.arrays(),run.cam.static_z,run.cam.static_color)
    p,q=runs
    assert p.cfg["sealed"] and q.cfg["sealed"]
    diff={k for k in p.cfg.keys()|q.cfg.keys() if p.cfg.get(k)!=q.cfg.get(k)}
    assert diff=={'guide','lane','name'},diff
    board=Covers(runs,.25)
    board.heading='Farxiga 5 mg   /   Same drum, different covers'
    board.subtitle=f'3D simulation  ·  {p.total} round tablets in identical starting poses  ·  7.1 mm diameter × 3.2 mm thick  ·  0.25× speed'
    fps=25
    stem=ROOT/f'sealed_covers_s{SEED}_{folder.name[-11:]}'
    still=stem.with_suffix('.png')
    video=stem.with_suffix('.mp4')
    with still.open('xb') as f:
        board.picture(1.32).save(f,format='PNG')
    with Image.open(still) as image:
        assert image.size==(W,H)
        image.verify()
    print(still,flush=True)
    board.write(video,fps)
    movie=cv2.VideoCapture(str(video))
    assert movie.isOpened() and movie.get(cv2.CAP_PROP_FPS)==fps
    count=0
    while True:
        valid,image=movie.read()
        if not valid:break
        assert image.shape==(H,W,3)
        count+=1
    movie.release()
    expected=math.ceil(board.max_t*fps/board.speed)+1+round(.6*fps)+round(2.4*fps)
    assert count==expected,(count,expected)
    print('Verified frames',count,'duration',count/fps,'seconds.',flush=True)


if __name__=='__main__':
    if sys.argv[1:2]==['--check-only']:
        check(Path(sys.argv[2]))
        sys.exit()
    capture_only=sys.argv[1:]==['--capture-only']
    folder=capture() if not sys.argv[1:] or capture_only else Path(sys.argv[1])
    check(folder)
    if not capture_only:render(folder)

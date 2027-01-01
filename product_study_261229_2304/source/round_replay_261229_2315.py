"""Reproduce fill 2401 and save the paired first turn. Run from the study root.

python source/round_replay_261229_2315.py
In separate simulation and display environments, run the first command
with --capture-only. Then pass the resulting round_demo directory to
this script in the display environment.
The rendering dependencies and cutaway conventions are in product_replay_261229_2308.py.
"""
import csv
import sys
from pathlib import Path
from datetime import datetime
from profiles_261229_2304 import ROOT

SEED=2401
PILL='far5'


def first_turn(folder,design):
    with next(folder.glob('cycles_*.csv')).open() as file:
        row, = [r for r in csv.DictReader(file) if r['pill']==PILL and int(r['seed'])==SEED
                and r['turn']=='1' and r['design']==design]
    for key in ('batch_limit_samples','batch_samples'):
        row.pop(key)
    return row


def capture():
    from refine_261229_2309 import bare, model, run
    return run([[bare(PILL),model(PILL,'edge')]],[SEED],1,'round_demo',cores=1,cap=True)


def check(folder):
    for design,archive,n in [('bare','bare_261229_2309',0),('edge','validation_261229_2308',1)]:
        old=first_turn(ROOT/'results'/archive,design)
        row=first_turn(folder,design)
        if old!=row:
            raise AssertionError({k:(old.get(k),row.get(k)) for k in old.keys()|row.keys() if old.get(k)!=row.get(k)})
        assert row['status']=='complete' and int(row['drops'])==n and int(row['pinch_ms'])<10
        print(design,'matches archived first turn across',len(old),'fields.',flush=True)


def render(folder):
    from product_replay_261229_2308 import Board,Run,W,H
    from PIL import Image
    import cv2
    import math

    class Covers(Board):
        def label(self,x,y,text,*args,**kwargs):
            text={'Bare':'Flat covers','On-edge pocket and guides':'Tapered covers',
                  'Inlet guides':'Cover tapers'}.get(text,text)
            super().label(x,y,text,*args,**kwargs)

    runs=[Run(next(folder.glob(f'{PILL}_{key}_s{SEED}_*.npz'))) for key in ('bare','edge')]
    p,q=runs
    diff={k for k in p.cfg.keys()|q.cfg.keys() if p.cfg.get(k)!=q.cfg.get(k)}
    assert diff=={'guide','lane','name'},diff
    board=Covers(runs,.25)
    board.heading='Farxiga 5 mg   /   Same drum, different covers'
    board.subtitle=f'3D simulation  ·  {p.total} round tablets in identical starting poses  ·  7.1 mm diameter × 3.2 mm thick  ·  0.25× speed'
    fps=25
    stem=ROOT/f'round_covers_s{SEED}_{folder.name[-11:]}'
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
    capture_only=sys.argv[1:]==['--capture-only']
    folder=capture() if not sys.argv[1:] or capture_only else Path(sys.argv[1])
    check(folder)
    if not capture_only:render(folder)

"""Two command timings crossed with two closure durations. One start only, solver step sensitivity."""
from beams_270101_1532 import *
from dataclasses import replace
with (D/'isolated_270101_1535.csv').open('x')as f:
    w=None
    for us in [62.5,31.25,15.625]:
        for delay in [0,40]:
            for ms in [75,120]:
                option=replace(c.immediate,lag=delay/1000.,closure=ms/1000.)
                
                r,=c.compare((9404,'solo',0,us,1),[option],438000000,impl=Capture)
                tr=Capture.last
                assert r['pose']=='7dd20d9d5223bc7e'
                data={k:r[k]for k in 'seed pose us first seen turn lower lower_s overlap_flag pinch_flag trip strict_broad'.split()}
                step=round(.01/tr.s.dt)
                data.update(onset_ms=delay,close_ms=ms)
                for h in [110,148]:
                    p=tr.full[h*step,-7:]
                    m=c.rotation(p[3:])
                    data[f'tilt_{h}']=round(float(np.degrees(np.arccos(abs(m[2,1])))),3)
                    data[f'blocked_{h}']=int(tr.arrays[2][h,0])
                    data[f'jaw_{h}']=int(tr.arrays[2][h,4])
                if us==62.5 and (delay,ms)in [(0,75),(40,120)]:
                    s=tr.s;m=s.model;d=s.data
                    first={}
                    for ix in range(13590,19000):
                        d.qpos[:]=tr.full[ix]
                        c.mj.mj_forward(m,d)
                        for hc in d.contact:
                            if hc.dist<0 and 159 in hc.geom:first.setdefault(int(hc.geom[0]if hc.geom[0]!=159 else hc.geom[1]),ix*us*.001)
                    print('first observed from 849.375 ms',delay,ms,first)
                if w is None:w=csv.DictWriter(f,fieldnames=data);w.writeheader()
                w.writerow(data);f.flush();print(us,delay,ms,r['turn'],r['strict_broad'])

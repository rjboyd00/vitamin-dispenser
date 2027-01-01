from hero_261231_1446 import *
sc.render.use_border=True
sc.render.border_min_x=.495
sc.render.border_max_x=.92
sc.render.use_crop_to_border=True
sc.cycles.samples=12
try:
    sc.cycles.denoising_use_gpu=True
    print(sc.cycles.denoising_use_gpu)
except Exception:pass
for j in (0,79,159):
    t=time.time();frame(j,HERE/f'sample{j}_261231_1448.png')
    print('Frame',j,time.time()-t)

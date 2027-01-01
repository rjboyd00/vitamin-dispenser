"""Grade transparent 3D renders on a softly lit background. No pose interpolation."""
from pathlib import Path
import sys, subprocess
import numpy as np
from PIL import Image,ImageFilter
from datetime import datetime
D=Path(__file__).resolve().parent
stamp=datetime.now().strftime('%y%m%d_%H%M')
frame_dir=D/'frames_261231_1448'
W,H=1280,720
y,x=np.ogrid[:H,:W]
g=np.exp(-(((x-905)/410)**2+((y-300)/410)**2)*1.04)
soft=np.exp(-(((x-890)/680)**2+((y-25)/295)**2)*.72)
dither=np.random.default_rng(155614).random((H,W))
rgb=np.stack([base+v*g+k*soft+dither for base,v,k in [(5,8,1),(18,32,9),(31,36,11)]],2)
bg=Image.fromarray(rgb.astype('uint8'))
def plate(i):
    a=Image.open(frame_dir/f'hero{i:03d}_261231_1448.png')
    assert a.size==(600,720)
    mask=a.getchannel('A')
    bbox=mask.getbbox()
    assert bbox[0]>0 and bbox[2]<600 and bbox[3]<720,(i,bbox)
    out=bg.copy()
    shadow=mask.resize((150,180)).filter(ImageFilter.GaussianBlur(7)).point(lambda v: v*.45)
    out.paste((2,12,21),(611,18,1211,738),mask=shadow.resize((600,720)))
    out.paste(a,(600,0),mask=mask)
    return out
if __name__=='__main__':
    for i in (0,74,120,159):
        plate(i).save(D/f'hero_still{i}_{stamp}.png')
    if '--video' in sys.argv:
        assert len(list(frame_dir.glob('*.png')))==160
        movie=D/f'orbit_{stamp}.mp4'
        cmd=['ffmpeg','-n','-loglevel','error','-threads','2','-filter_threads','1','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','25','-i','-','-an','-pix_fmt','yuv420p','-vcodec','libx264','-threads','2','-crf','13','-preset','fast','-movflags','+faststart',str(movie)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
            for i in range(160):
                ff.stdin.write(plate(i).tobytes())
            ff.stdin.close()
            if ff.wait():raise RuntimeError('ffmpeg')
        print(movie)

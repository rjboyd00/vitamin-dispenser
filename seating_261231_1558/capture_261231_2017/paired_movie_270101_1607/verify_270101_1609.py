"""Check the two source traces against fresh evaluations, then count and decode all movie frames."""
from extract_270101_1607 import extract,D,options
from pathlib import Path
import subprocess,json,numpy as np
if not __debug__:raise RuntimeError('Enable assertions')
for opt in options[1:3]:
    x,pose,r,parts=extract(opt)
    with np.load(D/(opt.name+'_270101_1607.npz'))as data:
        old=json.loads(str(data['report']))
        assert np.array_equal(x,data['states'])
        assert np.array_equal(pose,data['pose'])
        assert all(np.array_equal(v,data[k])for k,v in parts.items())
        assert json.loads(json.dumps(r,default=lambda v:v.item()))==old
        k=int(100*r['exit_s'])
        assert x[k,-5]>=-32 and x[k+1,-5]<-32
        print(opt.name,len(x),r['tick'],r['exit_s'],r['exit_speed'],r['screen'])
p=D/'motion_270101_1608.mp4'
record=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_frames,duration','-of','json',str(p)]))['streams'][0]
assert record['codec_name']=='h264' and int(record['nb_frames'])==400 and float(record['duration'])==16 and (record['width'],record['height'])==(1536,864) and record['r_frame_rate']=='25/1'
subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
print(record)

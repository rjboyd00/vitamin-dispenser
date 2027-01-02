"""Recompute the counterexample. Validate traces, crossings, pulse widths, image stream, and stored event rows."""
from extract_270101_1613 import extract,D,options
import csv,gzip,subprocess,json,numpy as np
if not __debug__:raise RuntimeError('Enable assertions')
path=D.parent/'paired_release_270101_1603'
def archived(stem):
    with gzip.open(next(path.glob(stem+'_*.csv.gz')),'rt')as f:
        return {(r['arm'],float(r['us'])):r for r in csv.DictReader(f)
            if r['case']=='7413'and r['load']=='pile'and r['rep']=='2'}
old=archived('risk');fine=archived('focus')
for opt in options[1:3]:
    x,pose,r,parts=extract(opt)
    with np.load(D/(opt.name+'_270101_1613.npz'))as src:
        assert np.array_equal(x,src['states']) and np.array_equal(pose,src['pose'])
        assert all(np.array_equal(v,src[k])for k,v in parts.items())
        assert json.loads(json.dumps(r,default=lambda v:v.item()))==json.loads(str(src['report']))
    for k in 'arm seed launch signals tick pocket ids pre holes pulse interlock wave screen overlap pinch dark_ms'.split():
        assert old[opt.name,62.5][k]==fine[opt.name,62.5][k]==str(r[k]),k
    crossings=[]
    for j,(t,_,_) in enumerate(r['crossings']):
        if t==0:continue
        k=int(t*100);z=x[:,-35:].reshape(len(x),5,7)[:,j,2]
        assert z[k]>=-32 and z[k+1]<-32
        crossings.append((j,t*1000-1240))
    assert [i for i,v in crossings]==[1,3]
    samples=[int(s.split('.')[0]) for s in r['wave'].split()]
    groups=np.split(samples,np.flatnonzero(np.diff(samples)>1)+1)
    widths=[.5*len(g)for g in groups]
    assert widths==([3.,5.]if opt.ms else [11.])
    if opt.ms:assert (groups[1][0]-groups[0][-1]-1)*.5==23.5
    print(opt.name,crossings,widths)
    print([(us,fine[opt.name,us]['holes'],fine[opt.name,us]['interlock'],fine[opt.name,us]['overlap'])for us in [31.25,15.625]])
clip=D/'crossings_270101_1614.mp4'
record=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_frames,duration','-of','json',str(clip)]))['streams'][0]
assert record['codec_name']=='h264' and int(record['nb_frames'])==350 and float(record['duration'])==14 and (record['width'],record['height'])==(1536,960) and record['r_frame_rate']=='25/1'
subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(clip),'-f','null','-'],check=True)
print(record)

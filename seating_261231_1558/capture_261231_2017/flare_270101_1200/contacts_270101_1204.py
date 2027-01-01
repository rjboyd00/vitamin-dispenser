"""Inspect all guide timeouts without changing the controller or removing contact."""
from shoulder_270101_1201 import *
import contact_270101_0148 as rec

with gzip.open(OUT/'runs_270101_1201.csv.gz','rt')as f:
    expected=[r for r in list(REF.values())+list(csv.DictReader(f))if r['outcome']=='guide']
options={a.name:a for a in [rollers[0],*arms]}
def forces(row):
    arm=options[row['variant']]
    cmd=int(row['cmd'])
    q=relabel(getrig(arm,AXES[0],int(row['case']),row['load'],int(row['rep']),125))
    q.errors=q.pair=1
    q.frames=[]
    reset_layout(q,arm,True,0.)
    series=q.series
    q.series=lambda n,*args,**kwargs:series(cmd,*args,**kwargs)
    rec.drv11.schedule(.002,0.,0,0)
    rec.drv11.do_what(0)
    try:rr,tt=arm.simulate(q,row['load'],'nominal')
    finally:rec.drv11.schedule(-1.,0.,0,0)
    late=np.zeros((24,40))
    rec.drv11.measured(late.ctypes.data)
    r=rr[-1]
    assert len(tt)==cmd
    for key in ('outcome','drive_ok','confirmed','through','numerical','prior','unit'):
        assert str(r[key])==row[key],(row['tag'],key,r[key],row[key])
    assert abs(r['tip_y']-float(row['tip_y']))<1.e-5
    j=int(r['front_body'])
    x=tt[-1][-120:,j]
    y=late[j]
    assert y[31]<1.e-7 and abs(y[32]-.120)<1.e-7 and abs(x[-1,5]-r['tip_y'])<1e-4
    mg=q.model.body_mass[-q.n+j]*.00981
    data={k:row[k]for k in ['variant','case','shape','rep','load','tag','cmd','prior','pose','tip_y','flat_deg']}
    doc=ET.fromstring(q.xml)
    data.update(leading_body=j,range_mm=np.ptp(x[:,5]),dual_ms=y[30]*1000,force_error_N=y[31],
        mass_g=mg/.00981,body_back_mm=x[-1,4],height_mm=x[-1,7],
        left_y_mm=max(readmesh(doc,'guide_flare-1')[1][:,1]),
        right_y_mm=max(readmesh(doc,'guide_flare1')[1][:,1]))
    for k,key in enumerate('other flareL flareR neckL neckR track roller pad peer gate'.split()):
        data[key+'_ms']=round(float(y[k]*1000),5)
        data[key+'_axial_weight']=round(float(y[10+k]/(.12*mg)),7)
        data[key+'_normal_weight']=round(float(y[20+k]/(.12*mg)),7)
    return [data]
if __name__=='__main__':
    sweep('contacts_270101_1204.csv.gz',forces,expected,3)

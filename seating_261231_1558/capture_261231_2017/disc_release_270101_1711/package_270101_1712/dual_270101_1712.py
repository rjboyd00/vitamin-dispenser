"""Optional additional tangent chord. All other deck dimensions are identical."""
from export_270101_1703 import *
from datetime import datetime
if __name__=="__main__":
    when=datetime.now().strftime('%y%m%d_%H%M')
    folder=here/('optional_dual_'+when)
    folder.mkdir()
    report={}
    for b in fixtures:
        p=b.parts()
        b.ray+=np.array([*pt(1.5,30),0])
        p['deck']=valid(p['deck'].cut(b.chord(.65)).clean())
        q=b.checks(p)
        s=p['deck'].translate((0,0,3))
        file=folder/f'dual_deck_{b.case}_{when}.stl'
        s.exportStl(str(file),tolerance=.006,angularTolerance=.033,relative=False)
        q['mesh']=mesh_report(file,s.Volume())
        # Individual STEP is local, in the same print orientation as the STL.
        cq.exporters.export(s,str(file.with_suffix('.step')))
        r=cq.importers.importStep(str(file.with_suffix('.step'))).val()
        assert len(r.Solids())==1 and r.isValid() and abs(r.Volume()-s.Volume())<1.e-4
        q['step_volume_delta_mm3']=abs(r.Volume()-s.Volume())
        q['offset_mm']=1.5
        report[b.case]=q
        print('ok',b.case,flush=True)
    with (folder/f'dual_verification_{when}.json').open('x') as f:json.dump(report,f,indent=2)
    

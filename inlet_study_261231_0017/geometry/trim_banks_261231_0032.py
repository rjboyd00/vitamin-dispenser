"""Trim fixed bank interiors only. Check occupied regions both ways after STEP import."""
from datetime import datetime
from pathlib import Path
import csv
import cadquery as cq
from assembly_261231_0030 import GROUPS,compare,tolerance,metrics,xyz
HERE=Path(__file__).resolve().parent
BANKS=('Transfer_left','Transfer_right')
BASE='twelve_neat'
TOL=1e-6

def volume(s):
    return sum(b.Volume() for b in s.Solids())

def read(path):
    a=cq.Assembly.importStep(str(path))
    assert len(a.toCompound().Solids())==len(GROUPS)
    assert all(a.objects[k].color is not None for k in GROUPS)
    bodies={k:a.objects[k].obj.Solids()[0] for k in GROUPS}
    assert all(b.isValid() for b in bodies.values())
    return a,bodies

def section_union(bodies):
    s=bodies['Cover'].fuse(*(bodies[k] for k in BANKS))
    assert s.isValid() and len(s.Solids())==1
    return s

def prepare(size,tag):
    stem=f'{BASE}_{size.lower()}'
    old=HERE/f'{stem}_261231_0031.step'
    dest=HERE/f'trimmed_{size.lower()}_{tag}.step'
    assert not dest.exists()
    ref,orig=read(old)
    m=metrics(orig,size,BASE)
    form=cq.Assembly(name=f'{BASE}_{size}_trimmed')
    shapes={}
    for name,body in orig.items():
        if name in BANKS:
            b=body.cut(orig['Cover']).clean()
            assert b.isValid() and len(b.Solids())==1
            body=b.Solids()[0]
        shapes[name]=body
        form.add(body,name=name,color=ref.objects[name].color)
    form.export(str(dest))
    check,save=read(dest)
    for k in GROUPS:
        compare(shapes[k],save[k])
    before=section_union(orig)
    after=section_union(save)
    cut=volume(before.cut(after))
    fill=volume(after.cut(before))
    delta=volume(after)-volume(before)
    assert max(cut,fill,abs(delta))<TOL
    removed=sum(orig[k].Volume()-save[k].Volume() for k in BANKS)
    tolerance(removed,m['static_cover_bank_intersection_mm3'])
    # Verify separately that none of the trimmed material was exposed to a capsule.
    outside=sum(volume(orig[k].cut(save[k]).cut(save['Cover'])) for k in BANKS)
    added=sum(volume(save[k].cut(orig[k])) for k in BANKS)
    overlap=sum(volume(save[k].intersect(save['Cover'])) for k in GROUPS if k!='Cover')
    assert max(outside,added,overlap)<TOL
    zroof=xyz(save['Cover'])
    floor=xyz(save['Transfer_floor'])
    y0=floor[:,1].min()
    opening=zroof[abs(zroof[:,1]-y0)<1e-5,2].min()-floor[:,2].max()
    tolerance(opening,m['transfer_start_vertical_opening_mm'])
    contact=max(save[k].distance(save['Cover']) for k in BANKS)
    assert contact<TOL
    report=dict(file=dest.name,original=old.name,solids=len(save),
        removed_mm3=removed,cover_overlap_after_mm3=overlap,bank_cover_distance_mm=contact,
        unshielded_removed_mm3=outside,new_bank_volume_outside_old_mm3=added,
        cover_bank_union_before_mm3=volume(before),cover_bank_union_after_mm3=volume(after),
        old_minus_new_mm3=cut,new_minus_old_mm3=fill,center_opening_mm=opening)
    print(report,flush=True)
    return report
if __name__=='__main__':
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    checks=[prepare(size,stamp) for size in ('H24','H22')]
    with (HERE/f'trim_checks_{stamp}.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=checks[0])
        writer.writeheader()
        writer.writerows(checks)

"""Alternate straight-sided pocket. Coordinates in mm, with a common rear lip and shaft axis."""
import math
import numpy as np

def cartridge(r):
    span=r['length_mm']+1.2
    half=(r['width_mm']+1.05)/2
    floor=math.sqrt(22**2-half**2)-r['thickness_mm']-.55
    assert 0<floor<22
    return span,half,floor

def parts(row,source):
    span,h,floor=cartridge(row)
    delta=span-24.75
    for item in source:
        i=item['id']
        if 69<=i<=119 and i!=94 or 121<=i<=129 and i not in (125,129):continue
        if i in [55,56,129]:
            v=np.array(item['vertices'])
            v[:,1]+=delta
            item=dict(item,vertices=v.tolist())
        yield item
    def prism(i,role,poly,rot=False,a=-15.2,b=15.2):
        return dict(id=i,role=role,move=0,rotor=int(rot),
                    vertices=[[x,y,z] for x,z in poly for y in (a,b+delta)])
    def arc(r,a,b,n):
        return [(r*math.sin(t),r*math.cos(t)) for t in np.linspace(a,b,n)]
    alpha=math.acos(floor/22)
    yield prism(121,'cradle',arc(22,alpha,2*math.pi-alpha,73),True,-12.375,12.375)
    for s in (-1,1):
        poly=[(h,floor)]+arc(22,math.asin(h/22),alpha,19)
        yield prism(122,'cheek',[(s*x,z) for x,z in poly],True,-12.375,12.375)
        mouth=h+.15
        outlet=max(7,h+.7)
        a=math.asin(mouth/22.6)
        b=math.pi-math.asin(outlet/22.6)
        curve=arc(22.6,a,b,25)
        for (x,z),(xx,zz) in zip(curve,curve[1:]):
            yield prism(82,'bore',[(s*x,z),(s*xx,zz),(31*s,zz),(31*s,z)])
        def wall(i,role,x,lo,hi,cap):
            return prism(i,role,[(s*u,v) for u in (x,31) for v in (lo,hi)],False,-cap,cap)
        yield wall(69,'throat',mouth,curve[0][1],52,12.675)
        yield wall(93,'outlet',outlet,-31,curve[-1][1],15.2)

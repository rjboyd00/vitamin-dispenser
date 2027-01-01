"""One geometric witness in plan, using the verified 3D poses in the certificate."""
from datetime import datetime
from scipy.spatial import ConvexHull
from verify_261231_1658 import verify, Catalog, HERE
import numpy as np

def draw():
    lib=Catalog(extended=True)
    cert=verify(HERE/'canonical_23_261231_1700.json',lib)
    example=next(e for e in cert['witnesses'] if e['pair']==[24,6665])
    p=lib.vertices(6665).astype(float)[:,[2,0,1]]
    q=[p@R+t for R,t in example['copies']]
    b=np.array(example['box'])
    n=np.array(example['normal'])
    wall=np.min(b/2-abs(np.array(q)))
    gap=(q[1]@n).min()-(q[0]@n).max()
    assert n[2]==0 and np.allclose(b,[15.5,15.5,3.5])
    scale=19
    d=scale*b[0]
    def polygon(v,x,color):
        plan=v[:,:2]
        hull=plan[ConvexHull(plan).vertices]
        points=' '.join(f'{x+scale*u:.4f},{266-scale*w:.4f}' for u,w in hull)
        return f'<polygon fill="{color}" points="{points}"/>'
    svg=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 538" width="840" height="538" role="img" aria-labelledby="title desc">
<title id="title">Two triangular tablets fit a pocket sized for one round tablet</title>
<desc id="desc">Top views of a 15.5 millimeter square pocket. One round tablet occupies the left pocket. Two identical triangles in the right pocket sit at opposite corners and point in opposite directions.</desc>
<rect width="840" height="538" fill="#fbfaf6"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#142f38">
<text x="420" y="37" font-size="24" font-weight="bold" text-anchor="middle">Two triangles can fit a pocket sized for one round tablet</text>
<text x="420" y="66" font-size="16" text-anchor="middle">The same 15.5 × 15.5 × 3.5 mm pocket, viewed from above</text>''']
    for x,h,label in [(223,'One round tablet','ID 24  ·  15 × 15 × 3 mm'),(617,'Two triangular tablets','ID 6665  ·  10.9 × 10.5 × 3 mm each')]:
        svg.append(f'''<text x="{x}" y="103" font-size="19" font-weight="bold" text-anchor="middle">{h}</text>
<rect x="{x-d/2}" y="{266-d/2}" width="{d}" height="{d}" stroke="#243f4c" fill="white" stroke-width="2"/>
<text x="{x}" y="442" font-size="16" text-anchor="middle">{label}</text>''')
    svg.extend([polygon(lib.vertices(24)[:,[2,0,1]],223,'#376885'),
                polygon(q[0],617,'#177265'),polygon(q[1],617,'#c05c2d')])
    dx=d/2*abs(n[1]/n[0])
    svg.append(f'''<line x1="{617-dx}" x2="{617+dx}" y1="{266-d/2}" y2="{266+d/2}" stroke="#243f4c" stroke-width="1.5" stroke-dasharray="5 4"/>
<path d="M64 463H776" stroke="#ccd4d2"/>
<text x="420" y="490" text-anchor="middle" font-size="17">The triangles have a {gap:.2f} mm gap perpendicular to the dashed line.</text>
<text x="420" y="516" text-anchor="middle" font-size="15">Minimum wall gap ≈ {wall:.2f} mm. These are rigid model placements. Loading paths were not tested.</text>
</g></svg>''')
    dst=HERE/('nesting_'+datetime.now().strftime('%y%m%d_%H%M')+'.svg')
    with dst.open('x')as f:f.write('\n'.join(svg))
    print(dst.name)
if __name__=='__main__':draw()

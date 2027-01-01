"""Can a centered pair sit inside the modeled pocket without any overlap?"""
import json,math,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source'))
from profiles_261229_2304 import vertices
c=json.loads((HERE/'pair_261229_2332.json').read_text())['config']
# Local +Y thickness becomes radial +Z. Local +Z length becomes axial -Y.
v=vertices(c) @ np.array([[1,0,0],[0,0,1],[0,-1,0]])
gap=.05
a=v+[0,0,c['seat']+c['thickness']/2+gap]
b=a+[0,0,c['thickness']+gap]
x,y,z=np.vstack([a,b]).T
# In each bore sector, the minimum distance to a straight segment of the
# inner wall is its chord's apothem. The simulator uses 21 segments per side.
r=22.5
amin=-math.acos(7/r)
amax=max(math.acos(abs(c[s][0][0])/r) for s in ('left','right'))
apothem=r*math.cos((amax-amin)/(2*21))
margins=dict(floor=z.min()-c['seat'],between=b[:,2].min()-a[:,2].max(),
    axial=c['span']/2-abs(y).max(),transverse=c['r']-abs(x).max(),
    radius=np.hypot(x,z).max(),minimum_wall_radius=apothem,
    bore=apothem-np.hypot(x,z).max())
assert min(margins.values())>0
print(json.dumps(margins,indent=2))

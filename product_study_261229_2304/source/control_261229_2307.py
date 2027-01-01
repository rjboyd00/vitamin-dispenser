"""Independent geometry, gravity, and outlet checks on one aligned body at a time."""
from datetime import datetime
from pathlib import Path
import json
import math

import mujoco as mj
import numpy as np

from batch_261229_2305 import CheckedTrial
from profiles_261229_2304 import DATA, MODES, vertices, model

ROOT = Path(__file__).resolve().parents[1]


def pose(c):
    """Return desired body-to-world mapping and a separately specified quaternion."""
    if c['name'] == 'edge' and c['shape'] in ('diamond','round'):
        return 'upright', np.eye(3), [1,0,0,0]
    if c['name'] == 'edge' and c['shape'] in ('bevel','caplet'):
        return 'side', np.array([[0,1,0],[0,0,1],[1,0,0]]), [.5,-.5,-.5,-.5]
    return 'flat', np.array([[1,0,0],[0,0,-1],[0,1,0]]), [math.sqrt(.5),math.sqrt(.5),0,0]


class GravityControl(CheckedTrial):
    def __init__(self,c):
        self.posture, rotation, quat = pose(c)
        self.source = vertices(c) @ rotation.T
        self.rest_height = c['seat'] - self.source[:,2].min()
        q = np.array([[0,0,self.rest_height+.10,*quat]],dtype=float)
        self.crossings = []
        super().__init__(c,q,0)
        self.initial_contacts = self.d.ncon

    def shake(self,goal):
        self.m.opt.gravity[:] = [0.,0.,-9810.]

    def advance(self,goal,speed):
        z = self.s.q[0,2]
        torque = super().advance(goal,speed)
        if z >= -32 > self.s.q[0,2]:
            self.crossings.append(float(self.d.time))
        return torque

    def check_geometry(self):
        """Match unordered compiled vertices in world coordinates to the specified geometry."""
        geom = self.m.geom('p0').id
        mesh = self.m.geom_dataid[geom]
        start = self.m.mesh_vertadr[mesh]
        points = self.m.mesh_vert[start:start+self.m.mesh_vertnum[mesh]]
        world = points @ self.d.geom_xmat[geom].reshape(3,3).T + self.d.geom_xpos[geom]
        error = np.linalg.norm(world[:,None,:] - self.s.q[0,:3] - self.source[None,:,:],axis=2)
        hausdorff = max(error.min(axis=1).max(),error.min(axis=0).max())
        assert hausdorff < .00001, hausdorff
        assert self.initial_contacts == 0 and self.initial_overlap == 0
        return float(hausdorff), np.ptp(world,axis=0).round(6).tolist()

    def support(self):
        """Vector sum of all contact reactions on the tablet in newtons."""
        total = np.zeros(3)
        force = np.zeros(6)
        tablet = self.m.geom('p0').id
        for i,contact in enumerate(self.d.contact):
            if tablet not in contact.geom or contact.efc_address < 0:
                continue
            mj.mj_contactForce(self.m,self.d,i,force)
            sign = 1 if contact.geom[1] == tablet else -1
            total += sign * (force[:3] @ contact.frame.reshape(3,3))
        return total * 1e-6

    def check(self):
        error,extents = self.check_geometry()
        self.hold(0,.25)
        early = []
        for _ in range(100):
            self.advance(0,4.2)
            early.append(self.support())
        self.hold(0,1.475)
        samples = []
        for _ in range(1000):
            self.advance(0,4.2)
            samples.append(self.support())
        support_z = float(np.mean(samples,axis=0)[2])
        predicted = self.cfg['mass']*.00981
        rel = abs(support_z / predicted - 1.)
        rest_error = float(self.s.q[0,2]-self.rest_height)
        # A faceted body may rock onto a neighboring face. Measure the actual
        # bottom vertex above the floor, retaining center shift for diagnostics.
        mj.mj_forward(self.m,self.d)
        g = self.m.geom('p0').id
        mesh = self.m.geom_dataid[g]
        start = self.m.mesh_vertadr[mesh]
        points = self.m.mesh_vert[start:start+self.m.mesh_vertnum[mesh]]
        bottom = (points @ self.d.geom_xmat[g].reshape(3,3)[2]).min() + self.d.geom_xpos[g,2]
        gap = float(bottom-self.cfg['seat'])
        assert rel < .001 and abs(gap)<.05, (self.cfg['pill'],self.cfg['name'],rel,gap)
        row, = self.run(1)
        assert bool(self.crossings) == (row['drops']==1)
        return dict(pill=self.cfg['pill'],mode=self.cfg['name'],posture=self.posture,
                    initial_contacts=self.initial_contacts,mesh_error_mm=error,extent_xyz_mm=extents,
                    center_shift_mm=rest_error,floor_gap_mm=gap,expected_weight_N=predicted,measured_vertical_N=support_z,
                    relative_weight_error=rel,early_vertical_N=float(np.mean(early,axis=0)[2]),
                    early_relative_error=float(abs(np.mean(early,axis=0)[2]/predicted-1.)),crossings_s=self.crossings,exits=sorted(map(int,self.departed)),
                    status=row['status'],drops=row['drops'],pinch_ms=row['pinch_ms'],
                    exit_z_mm=float(self.s.q[0,2]),end_angle_deg=float(np.degrees(self.angle[0])),
                    margin_mm=float(row['margin_mm']),samples_at_cap=self.full)

def main():
    warnings=[]
    prev = mj.get_mju_user_warning()
    mj.set_mju_user_warning(warnings.append)
    try:
        rows=[GravityControl(model(pill,mode,shake=0,initial=0)).check()
              for pill in DATA for mode in MODES]
    finally:
        mj.set_mju_user_warning(prev)
    failures=[r for r in rows if r['status']!='complete' or r['drops']!=1 or r['exits']!=[0]
              or len(r['crossings_s'])!=1 or r['exit_z_mm']>=-32 or r['pinch_ms']>=10]
    out=dict(engine=mj.__version__,numpy=np.__version__,
        protocol='Individually centered, aligned, and released 0.10 mm above the pocket floor. No shaking. Early support over 250 to 275 ms. Equilibrium support over 1.75 to 2.00 s using a 0.1 percent error criterion. Measure floor clearance using the actual bottom vertex after settling. Compare per-step center crossings below -32 mm with the regular 5 ms unique count. One full motor turn requested.',
        limit='Gravity controls check fit and count logic for pre-aligned rigid models. They provide no estimate of random feed performance or shell damage.',
        warnings=warnings,rows=rows,failures=len(failures),
        max_mesh_error_mm=max(r['mesh_error_mm'] for r in rows),
        max_relative_weight_error=max(r['relative_weight_error'] for r in rows))
    dest=ROOT/'checks'/datetime.now().strftime('control_%y%m%d_%H%M.json')
    with dest.open('x') as f:json.dump(out,f,indent=2)
    print(dest,len(rows),'cases',len(failures),'failures',warnings,'warnings',out['max_mesh_error_mm'],out['max_relative_weight_error'])
    for r in failures:print(r)
    if warnings or failures:raise RuntimeError('Inspect control exceptions above.')

if __name__=='__main__':
    main()

"""Normal impacts in g, mm, and seconds across starting phases of a time step."""
import mujoco as mj
import numpy as np

def rebound(dt,tau,zeta):
    m=mj.MjModel.from_xml_string(f"""<mujoco><option timestep="{dt}" gravity="0 0 0" integrator="implicitfast" solver="Newton" iterations="12" cone="elliptic"/>
      <default><geom solref="{tau} {zeta}" solimp=".94 .99 .1" condim="6"/></default><worldbody>
      <geom type="plane" size="30 30 1"/>
      <body><freejoint/><geom type="sphere" size="4" mass=".75"/></body></worldbody></mujoco>""")
    d=mj.MjData(m)
    obs=[]
    for phase in (np.arange(12)+.5)/12:
        mj.mj_resetData(m,d)
        d.qpos[2]=4+800*dt*phase
        d.qvel[2]=-800
        deepest=0
        for j in range(round(.008/dt)):
            mj.mj_step(m,d)
            deepest=max(deepest,4-d.qpos[2])
        obs.append([d.qvel[2]/800,deepest])
    x,y=np.array(obs).T
    return [round(n,3) for n in (x.min(),x.mean(),x.max(),y.mean())]
if __name__=='__main__':
    for dt in [.00025,.000125]:
        for tau in [.0005,.00075,.001]:
            for zeta in [.44,.55,.65,.8]:
                print(dt,tau,zeta,*rebound(dt,tau,zeta))

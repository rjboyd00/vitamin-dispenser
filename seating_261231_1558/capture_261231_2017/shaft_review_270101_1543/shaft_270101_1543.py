"""Independent screening of the existing feed crank. Python 3.9+, no third-party libraries."""
import csv
import gzip
import json
from math import cos, hypot, pi, radians, sin, sqrt, tau
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
GEOM = HERE.parent / "wear_gap_270101_1447"
WING = HERE.parent / "double_stop_270101_1503" / "wing_270101_1512.csv.gz"
R, L, B = 2.7, 1.25, radians(115)
RAIL, BASE, LIMIT, LOOP = 12, 425, 4e6, .004  # g, g mm², g mm²/s², s
EDGES = 12 * 35 * 37 / (13 * 10)
FREQ = (12, 14, 15, 16, 17, 18)
G = 9810
S = R*R + L*L
A = sqrt(.5 * (S + sqrt(S*S - 4*(R*L*cos(B))**2)))
H = RAIL * hypot(-R*R + L*L*cos(2*B), L*L*sin(2*B))
path = sum(hypot(R*cos(i*tau/8192), L*sin(i*tau/8192-B)) for i in range(8192))*tau/8192
check = json.loads((GEOM / 'motion_270101_1451.json').read_text())
assert abs(path - check['curved_path_mm']) < .0001
assert abs(18*tau*A - check['nominal_peak_speed_mm_s']) < .001

def surface():
    mesh = json.loads((GEOM / 'center_270101_1448.json').read_text())
    slopes = []
    for part in mesh:
        if part['name'] in ('m50','m51','m52','m59','m60','m61'):
            (y0,z0),(y1,z1) = sorted((y,z) for x,y,z in part['points']
                                      if abs(abs(x)-1.4)<.001 and z>19)
            slopes.append((z1-z0)/(y1-y0))
    assert len(slopes)==6 and max(slopes)-min(slopes)<1e-5
    return mean(slopes)

def integrate(hz, brake, phase=0., dt=1/16000):
    """Unloaded stop or 3 N mm steady brake-load trial. Same speed controller as stroke C++."""
    w0 = tau*hz
    w = w0
    theta = phase
    sat = 0
    n = round((.12 if brake else 8/hz)/dt)
    low = w
    peak = 0
    for i in range(n):
        t = dt*i
        cmd = w0*(.5+.5*cos(pi*min(1,t/.07))) if brake else w0
        j = BASE+2*RAIL*((R*cos(theta))**2+(L*sin(theta-B))**2)
        ff = RAIL*(-R*R*sin(2*theta)+L*L*sin(2*(theta-B)))*w*w
        request = j*(cmd-w)/LOOP + ff
        drive = max(-LIMIT,min(LIMIT,request))
        load = 0 if brake else -3e6
        nxt = w+dt*(drive+load-ff)/j
        theta += .5*dt*(w+nxt)
        w = nxt
        peak = max(peak,abs(drive))
        sat += abs(request)>LIMIT
        low = min(low,w)
    if brake:
        assert abs(w)<.0001*w0 and sat==0
        assert abs((theta-phase)/tau - hz*(.035+LOOP))<.001
    else:
        assert low>0
    return (theta-phase)/tau,peak/1e6,100*sat/n,100*low/w0

def tables():
    k = surface()
    eff = hypot(L*sin(B)-k*R,L*cos(B))
    a,b = [],[]
    for f in FREQ:
        w = f*tau
        torque = H*w*w/1e6
        acc = A*w*w/1000
        p = .004*w
        a.append(f"| {f} | {60*f} | {A*w:.1f} | {acc:.1f} | {.012*acc:.3f} | {eff*w*w/G:.2f} | {torque:.3f} | {p:.3f} |")
        rev, _, _, _ = integrate(f,True)
        stop = max(integrate(f,True,i*tau/36)[1] for i in range(36))
        _,_,sat,low = integrate(f,False)
        _,_,sat2,low2 = integrate(f,False,dt=1/32000)
        assert abs(sat2-sat)<.5 and abs(low2-low)<.1
        b.append(f"| {f} | {EDGES*f*LOOP:.2f} | {1000/(8*f):.2f} | {rev:.3f} | {stop:.2f} | {sat:.1f}% | {low:.1f}% |")
    return k, sqrt(G/eff)/tau, '\n'.join(a), '\n'.join(b)

def observations():
    with gzip.open(WING,'rt') as fh:
        rows = [r for r in csv.DictReader(fh) if r['arm']=='sweepV75']
    assert len(rows)==801
    def data(name):
        return [float(r[name]) for r in rows]
    sat = data('saturated_s')
    slow = data('max_slow_s')
    return (f"Across {len(rows)} archived sweepV75 simulations at 18 Hz, median peak drive torque was "
            f"{median(data('peak_drive_Nmm')):.2f} N·mm. The controller saturated in {sum(x>0 for x in sat)} "
            f"runs for up to {max(sat):.3f} s per run. In {sum(x>=.05 for x in slow)} runs the crank spent at least "
            f"50 ms continuously below 20% speed while commanded above 80%. The longest such event lasted "
            f"{max(slow):.3f} s.")

def report():
    k,threshold,mechanics,control = tables()
    j0 = BASE + 2*RAIL*(R**2+(L*sin(B))**2)
    current = .10 + (.42-.10)*4/(.046*98.0665)
    return f"""# Can the stair drive hold a gentler speed?

**Use measured crank speed to judge each setting.** A change from 18 to 14 Hz cuts nominal peak rail acceleration and alternating torque by 39%, and shortens travel during braking by 22%. The same resisting torque causes a larger fractional speed loss at 14 Hz with the current controller. Confirm that throughput holds up under load before choosing a slower setting. All figures here are calculations or simulator outputs. No hardware or pill damage tests were performed.

## What actually changes

The two nominal 12 g halves balance each other's gravitational torque. Both halves speed up and slow down together along their elongated orbits, so their inertial torques add. For the [compiled geometry](../wear_gap_270101_1447/center_270101_1448.json) and [linked crank](../double_stop_270101_1503/stroke_270101_1508.cpp), the table gives peak rail speed and acceleration, the force to accelerate one rail, the acceleration normal to a tooth divided by gravity's normal component, peak unloaded torque for both rails, and shaft power **if** held at the model's 4 N·mm limit.

| Hz | rpm | mm/s | m/s² | N per rail | Normal ratio | N·mm | W at limit |
|---:|---:|---:|---:|---:|---:|---:|---:|
{mechanics}

At constant crank speed ω, the orbit is y = 2.7 sin θ and z = 1.25 cos(θ − 115°) in mm. Each peak follows from the long radius {A:.3f} mm times ω or ω². The short axis also contributes to torque through half the derivative of rotational inertia times ω². Force in the table excludes gravity, collisions, bearing loads, and guide friction. **It cannot predict pill damage.**

A point riding one planar tooth face can lose contact when g + z″ − k y″ goes negative. The six inlet faces m50–52 and m59–61 have longitudinal slope k = {k:.4f}. That single-face threshold is **{threshold:.2f} Hz** versus {sqrt(G/L)/tau:.2f} Hz for a horizontal surface. Even 12 Hz allows lift. A pill spanning several contacts, rolling, or sliding need not follow this calculation.

Each rail travels {path:.2f} mm per cycle at every speed. If a guide rubs, fewer cycles per second can still mean similar or greater sliding distance per successful transfer. Compare cycles per transfer and actual debris. Slowing does nothing for the nominal [side gap](../wear_gap_270101_1447/clearance_270101_1455.md) of 0.20 mm. Keep added liners out of that gap.

## Braking and resisting torque

| Hz | Encoder edges in 4 ms | 8 marks, ms apart | Turns to stop | Peak stop N·mm | Time at limit under drag | Min speed under drag |
|---:|---:|---:|---:|---:|---:|---:|
{control}

- **Brake columns.** From steady speed, no contact or drag, 70 ms half-cosine command, 4 ms response time, 425 g·mm² base inertia, 36 initial phases. Peak is the largest absolute value measured across these stops. The integrated motion after issuing that command is approximately 39 ms times frequency. Add another 0.18 turn at 18 Hz or 0.14 turn at 14 Hz for every 10 ms of detection delay. An unpowered coast can differ substantially.
- **Drag columns.** An artificial 3 N·mm resisting step at full speed tests sustained loading at 75% of the model limit for eight nominal periods. It is a controller challenge, separate from pill trials. With the existing proportional loop, the unloaded tracking term balances a sustained load only after speed falls. Less time at the torque limit can occur alongside poorer speed tracking. Halving the integration step from 62.5 to 31.25 μs changed minima by under 0.1 percentage point and saturation by under 0.5 point. The saturation percentages near 17 Hz have limited precision.
- **Pill runs.** {observations()} These [existing cases](../double_stop_270101_1503/wing_270101_1512.csv.gz) illustrate occasional sustained loading. They do not establish real failure frequencies or the outcome at other speeds.

**Startup is a separate limit.** The [solver](../double_stop_270101_1503/stroke_270101_1508.cpp) initializes crank speed at the target. At rest and phase zero, a step command through the same 4 ms controller would request {j0*tau*12/LOOP/1e6:.1f}–{j0*tau*18/LOOP/1e6:.1f} N·mm for 12–18 Hz. Every setting would clip. A 100 ms half-cosine speed ramp has an unloaded upper bound of {(BASE+2*RAIL*A*A)*tau*18*pi/(2*.100*1e6)+H*(tau*18)**2/1e6:.2f} N·mm at 18 Hz for perfect tracking, from maximum inertia times peak angular acceleration plus peak variable-inertia torque. Test the ramp as a new condition because it changes early contact timing.

## What the proposed electronics can verify

The [electronics plan](../electronics_270101_1449/wiring_270101_1453.md) powers a nominal 6 V motor from 5 V. [Pololu's 6 V ratings](https://www.pololu.com/product/5155/specs) give 3,100 rpm and 0.10 A unloaded, and 2,300 rpm, 4.51 N·mm, and 0.42 A at maximum efficiency. A straight current-versus-torque interpolation puts 4 N·mm near **{current:.2f} A**. That is close to the [manufacturer's general quarter-stall guideline](https://www.pololu.com/product/5155) of 0.40 A using 1.6 A extrapolated stall. This rough reference cannot set the driver's trip current or establish 5 V performance. Current can stay high at low speed, and cycle time can grow. Log root mean square winding current, case temperature, duty, and supply sag over repeated runs plus deliberate stalls with an independent cutoff.

The [DRV8833 carrier](https://www.pololu.com/product/2130) is rated around 1.2 A continuous per channel and ships with adjustable current limiting disabled. Configure and verify current limiting before any blocked-shaft test. A supply-current reading alone misses winding-current recirculation. Test a controlled stop and a power-loss coast separately. The [driver truth table](https://www.ti.com/lit/ds/symlink/drv8833.pdf) distinguishes braking from low/low coasting.

### Bench gates using inert blanks only

1. **Measure first.** Count both edges of both motor encoder channels. The 12 counts and 35×37/(13×10) gearing give {EDGES:.2f} edges per crank turn before slip. One edge in 4 ms changes a count-based estimate by {1/(EDGES*LOOP):.2f} Hz. Timestamp edges over several intervals, and calibrate crank phase using an index and eight proposed marks downstream of the clutch. A single witness pulse per turn arrives only every 56–83 ms. It cannot certify a 50 ms stall response. Start with a ramp and measure loaded startup separately because the model starts at speed.
2. **During motion.** Log commanded and observed phase, velocity, drive limit, jaw positions, optical detections, and temperature on one clock. Inhibit transfer on disagreement, encoder loss, driver fault, or excessive current. As a diagnostic, latch a stall if the crank remains below 20% while commanded above 80% for 50 ms. Use independent hardware protection for shorter events. Treat those numerical thresholds as provisional, and measure nuisance trips and missed slips.
3. **Before release.** Require a verified stationary crank, closed jaw positions, and independent count agreement. Block release, isolate the output, and require deliberate inspection and reset after any discrepancy. No automatic retry of an uncertain dose. Compare speed tracking, stop position, and delivery against the matched simulator traces before relying on a speed ranking. If the real controller adds integral feedback or changes ramps, rerun the model with that control law.

Run `python3 -B shaft_270101_1543.py` in this folder for the report on standard output. The code checks the orbit against the archived path and peak speed, then reads the original trial table. It uses only the Python standard library.
"""

if __name__ == '__main__':
    print(report(), end='')

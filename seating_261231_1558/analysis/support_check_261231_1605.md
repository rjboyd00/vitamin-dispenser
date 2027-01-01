# Sliding support clearance and timing check

**The two slides clear the modeled hardware throughout their travel. They can close through a tilted capsule.** Two stalled examples already had two capsules across the slide plane when insertion began. A prescribed stroke can create large simulated overlaps. Treat those cases as mechanical failures. The computed peak forces cannot establish shell damage or a required actuator force.

## Hardware

I bounded the entire motion of each modeled part in the four fork versions of stock, ease, dip, and crest. The check includes all drum angles, every stair position, and the full pulse excursion. A positive gap between the bounding boxes certifies separation throughout the stroke. These are conservative nominal dimensions, before printing error, guide play, deflection, or runout.

| Nearest part to a slide | Minimum guaranteed gap, mm |
|---|---:|
| Upper and lower guides | 0.250 |
| Other hardware, including lip, rails, and cover | 0.675 |
| Drum and end discs | 0.850 |
| Opposite slide at full insertion | 3.300 |

Each side moves 3.40 mm. The tip at rest is recessed just 0.175 mm from the throat face and its vertical leading edge is only 0.45 mm tall. Check the slot and tip on a printed coupon before applying a load. The comparison with the unslotted control includes both the guide cutout and the moving slides.

## Timing and interference

The [prescribed drive](../source/monitor_261231_1601.hpp) inserts from 160 to 40 ms before the rotation command and starts retracting 200 ms after it. Neither seating nor measured angle gates this motion. In 184 completed fork commands in the audit sample, interpolation between 5 ms frames put the 45° crossing at about 189–190 ms. At the start of retraction the drum angle ranged from 47.45° to 47.62°. The two stalled commands reached only 2.06° and ended about 202 ms after rotation was commanded.

| Crest fork trace | Turn | Capsule IDs | Pitch at start of insertion | Peak solver overlap | Peak on one support and body |
|---|---:|---|---|---:|---:|
| [BI1, 155942](../traces/screen/crest_fork__155942.npz) | 7 | 6 and 9 | 47.7° and 67.3° | 2.58 mm | 20.65 N |
| [BE1, 155946](../traces/screen/crest_fork__155946.npz) | 3 | 4 and 5 | 73.9° and 46.8° | 2.58 mm | 20.66 N |

Both capsule diameters were 8.34 mm. At the frame nearest closure, each axis crossed the 3.30 mm slit near its center at a height of 23.05 mm. Each radius extended about 2.52 mm into **each** support. The 8 N/mm contact spring explains the order of magnitude of the simulated load. A useful follow-up is to measure whether a compliant drive can yield or retract before a tilted capsule gets trapped.

## What the diagnostics establish

* The [observer](../source/loader_261231_1601.py) reports a conservative clearance through 45° or until a stop. Positive clearance certifies separation from the ideal swept drum. A negative value alone does not establish contact. Check the separate rotor contact flag. Before a valid seat exists, the excluded body is the frontmost nose and may be the upper capsule.
* The older seat flag admits radial extent up to 22.55 mm. The flat interval requires the 22.00 mm radius, both endpoint floor gaps between −0.05 and +0.25 mm, and alignment within 3° of the drum axis. It measures pose persistence without requiring floor load or zero motion. The 5 ms traces agreed with all 34,756 sampled frames in reported flat intervals and all 14,340 sampled guard frames. They cannot verify every solver step or resolve short force peaks.
* The [contact kernel](../source/feed_contacts_261230_1531.hpp) sums normal vectors per body and drive group. The support peak covers the dwell and subsequent motion. It is neither actuator thrust nor contact pressure. The roof contact category also includes the supports and hopper wings. The fixed lower guides overlap existing fixed lands at heights of 22.0–22.6 mm, so coincident contact responses remain possible. This overlap predates the slide cutouts.

Run the [read-only script](clearances_261231_1604.py) with Python 3 and NumPy. It checks the first six matched development starts, seeds 155941–155946, across all eight [screen designs](../source/changes_261231_1602.py). It examined 378 attempted commands. The saved left-slide positions matched the command within 0.000001 mm. The right slide is mirrored in code. This audit covers the prescribed drive only. It does not estimate a failure rate, test the spring variant, or validate a physical device.

# Where Ease traps a capsule

**The final moving tooth pushes a skewed capsule into the low cover.** Of 241 commanded turns with sustained feeder warnings in Ease, 239 also showed that same-body geometry at a saved frame during the turn. Every one of the 48 Ease starting piles showed this behavior. The high-risk spot is just before the fixed ramp, well upstream of the drum.

| Unassisted design | Attempted turns | Feeder warnings | Opposing overlap | Both in one turn | Outer gap L / R, mm |
|---|---:|---:|---:|---:|---:|
| Stock | 375 | 13 | 0 | 0 | 12.97 / 10.94 |
| Ease | 375 | 241 | 277 | 239 | 7.24 / 6.83 |
| Dip | 381 | 8 | 13 | 5 | 6.85 / 6.29 |
| Crest | 377 | 20 | 17 | 11 | 9.41 / 8.32 |

The gap is the minimum **vertical** distance over a full orbit from the outer plateau of each front tooth to the sloping roof above its forward edge. Ease retains 10.87 / 10.46 mm at the two inner edges. A capsule leaving the centerline can meet less headroom than its 8.34–8.56 mm diameter. Dip's even smaller outer clearance and much lower count show why a clearance check alone cannot rank feed reliability.

## Evidence

* In Ease, 5,474 of 5,477 opposing body samples involved the final left tooth or the right quarter-tooth. On each affected turn the most severe sampled squeeze had a median pitch of 12.26°, plan angle of 31.34° from forward, and tooth contact position of −22.22 mm along the feed axis. The fixed cover changes slope at −21.675 mm.
* In [Ease 155941](../traces/screen/ease__155941.npz), the worst observed bodies on commands 1–4 were 9, 9, 4, and 3. At 2.935 s on command 2, the right tooth point was at (5.47, −22.36, 32.37) mm. A roof point was at (5.92, −21.675, 38.70) mm. The body pitched 12.84° with 27.02° of yaw. Sampled overlaps were 1.28 and 0.81 mm.
* Of the 5,477 Ease samples, 4,530 had coincident points and normals on both roof panels within 0.0001 mm and 0.0001 in unit-vector distance. The solver can count both contacts. Magnitudes may be inflated, and the material model allows substantial overlap. Force readings cannot establish real shell loads.

An opposing overlap requires one body to overlap a moving tooth and a fixed cover by at least 0.10 mm each with normals over 120° apart. The threshold highlights substantial geometric conflicts. The solver warning separately requires at least 0.5 N opposing a feeder group for 10 ms. Events on the same turn need not be simultaneous. Repeated frames are correlated. Five-millisecond samples can miss short contacts. These are matched development piles with no supports, not holdout results.

[Per-turn evidence](roof_events_261231_1610.csv) includes each turn's most severe opposing pair by smaller overlap. The toe column includes the fixed outriggers. To reproduce in a clean analysis directory run the [NumPy and SciPy script](roof_pinches_261231_1610.py) against all 192 corresponding saved traces. It reconstructs the segment-to-convex-solid gaps using the stored frame positions. It does not rerun the dynamics.

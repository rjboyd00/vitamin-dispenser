# Matched capsule starts and collision geometry

[Benchmark JSON](benchmark_261230_1110.json) · [Reference replay log](reference_check_261230_1113.csv) · [Initial contact check](initial_contact_261230_1112.csv)

The export covers six hard capsule profiles, two seeds each, four feed geometries, and three archived time steps. The same 12 piles appear repeatedly. Every pile has 16 rigid bodies of one profile. There are 144 paired simulation starts and 271 recorded turns. A failed first turn precludes the second. This set was used during prior development. It cannot estimate real dispenser reliability.

## What was verified

- Rebuilt each settled stack using the original 250 microsecond packing step and sliding coefficient 0.30. All 12 pre-translation positions and orientations matched the archived SHA-256 digests. The reference solver then reproduced all 92 recorded fields on every one of the 271 turns, including collisions, flags, pauses, and exit identities. Verified with Python 3.12.8, MuJoCo 4.2.0, and NumPy 2.6.0.
- Checked the exported geometry at the starting angle against the compiled world coordinates. Maximum transform difference was below 10⁻¹² mm, and maximum outward-plane error among mesh points was under 0.000001 mm. Every triangle edge has one oppositely oriented mate. These checks concern numerical consistency only.
- Substituting smooth capsules at the same poses changed the largest initial overlap per fill from 0.007–0.031 mm for faceted surfaces to 0.097–0.130 mm for smooth surfaces. This reflects a geometry change. In the smooth case each fill had 20–28 contacts exceeding 0.05 mm. The largest smooth overlaps occurred between capsules. Smooth shell and wall peaks ranged from 0.053 to 0.087 mm. The separate solver's [immediate-start results](../results/properties_261230_1113.csv) reproduce the 12 smooth initial maxima to within the output rounding tolerance of 0.000001 mm.
- The new solver's 15 ms radius ramp starts 0.15 mm smaller and grows to nominal size with the centerline length held constant. This reduces initial interference and changes the early motion. Compare against the immediate-start case. The ramp is a modeling decision and has no measured basis.

## Reading the file

All coordinates use millimeters. Mass uses grams, time uses seconds, and inertia uses g mm². Coordinate order is X, Y, Z. The feed travels toward +Y, and +Z points upward. The drum rotates about +Y at the origin. The pocket faces upward at 0° and begins at −65°.

| JSON key | Meaning |
|---|---|
| packs | One record per pill and seed. q rows are world X, Y, Z, qw, qx, qy, qz. Start all translational and angular velocities at zero. Capsule axes are local +Z. The original digest is over q_before_offset in row-major little-endian float64. The offset already applied to q is [0, −58, 36] mm. |
| geometries[design][drum] | Each assembly has 117 static pieces for low or 121 for the other designs, plus nine rotor pieces. Static vertices are world coordinates. Rotor vertices are in the zero-angle drum frame. All poses are baked in except drum rotation. Faces use zero-based indices into vertices. |
| capsules[pill] | Original compiled convex collision surface in capsule-local coordinates. For the smooth approximation, radius is half the diameter, and the segment between hemisphere centers has length equal to total length minus diameter. |
| configs[design][pill] | Original nominal settings, including the 0.012 N m drive limit, frequency, and loading timing. stage_configs retains the three archived configurations separately. |
| baselines | Archived individual turns. Design names omit resolution suffixes. Each record includes source, step_us, pill, seed, turn, clean, ordered, and recorded events. An ordered success additionally requires the first waiting identity to be seated, clear of the lip, and delivered alone. |
| checks | Per-assembly geometry counts and numerical errors. |

The wall pieces form a physical enclosure collectively. The bottle's cylindrical wall boxes continue beyond the rigid ceiling because the packing fixture reused an extended tube. The lid limits occupied space to Z ≤ 144 mm. The catch floor begins at −52 mm. The opening is checked near −29 mm, followed by the −32 mm detector. A new simulation that removes detected pieces has a different catch boundary.

Side labels are negative versus positive X for the chute, housing, and drum flanks. End discs use negative versus positive Y. They were exact cylinders in MuJoCo. Their radius, half_length, center, and axis are also supplied analytically. A 128-sided inscribed representation is included for polygonal solvers. It can underestimate a 22 mm radius by 0.00663 mm at a facet midpoint. Multiple neighboring solids can contact a capsule across seams. Inspect loads near joins when comparing contact models.

## Reproduction

To run the fixed 250 microsecond torque-clock comparison from these exported starts, use the bundled Python dependency snapshot. The driver checks all 24 control turns against the original results, then evaluates 50, 25, and 12.5 microsecond integration steps. It preserves the original 1 ms warning monitor and adds opposing-load measurements every solver step. A flag in either column is a numerical warning. There is no shell damage model.

```sh
python source/original_261230_1113.py
```

The following optional audit commands rebuild the supplied input and verify the historical results. They expect the previous handoff_study_261230_0157 folder alongside this study, including the original source, reference tables, configuration, and verify, sensitivity, and refine result folders. The supplied JSON suffices to run the new experiment without that older folder. Run from the study root in a fresh copy. New outputs use minute stamps and refuse overwrites.

```sh
python source/inputs_261230_1110.py
python source/replay_check_261230_1111.py input/benchmark_261230_1110.json
python source/initial_contact_261230_1112.py input/benchmark_261230_1110.json
```

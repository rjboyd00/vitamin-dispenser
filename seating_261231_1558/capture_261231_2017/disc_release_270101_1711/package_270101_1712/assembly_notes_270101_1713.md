# Tilted disc bench test

**First print the bearing coupon only.** Measure the actual bearings, screw, washers, and coupon. A rubbing disc cannot tell us whether a blank fits. This open, hand-operated fixture is for inert replicas only. It has no automatic stop, covered drive, optical electronics, bottle feed, or assurance of singulation. No physical build or sensor result is claimed.

![How the stand, handwheel, and inspection point fit together](overview_270101_1705.png)

## Choose one fixture

In `parts_270101_1703`, open the corresponding assembly STEP file to inspect the installed position. The assembly includes simplified smooth hardware envelopes. Print the individual STL files only, at 100% scale in millimetres. Each is already oriented for printing.

| Part | Quantity |
|---|---:|
| Bearing coupon, common to both | 1 |
| Stand cheek, identical left and right | 2 |
| Catch tray | 1 |
| Matching deck and rotor, start with #2566 | 1 each |
| Matching inert blank | 2 |

The optional dual-port folder contains a replacement deck for each case. Choose this version if comparing two beams. It retains the original ports. The illustration shows the single-port version. Label the underside of each deck and rotor outside the running areas. Never mix case numbers.

| Geometry in mm | #2566 octagon | #10429 triangle |
|---|---:|---:|
| Blank length × width × thickness | 9.4 × 6.0 × 3.4 | 12.7 × 6.1 × 3.2 |
| Pocket inner radius | 34.536 | 34.217 |
| Pocket half-angle | 8.566° | 11.120° |
| Printed plate thickness | 2.10 | 1.90 |
| Nominal top above backing | 2.40 | 2.20 |
| Inspection height above backing | 3.90 | 3.70 |
| Inspection radius | 38.268 | 38.109 |
| Pair center radii at loading | 36.348 and 39.848 | 36.289 and 39.589 |

The disc radius is 41.60 inside a 42.00 radius wall. Each backing has a top opening from one millimetre inside the pocket root to radius 42, extending 6° beyond each side of the pocket. The opening runs through 3 mm of backing and includes a second cut along gravity. This relieves the downhill edge by 4.28 mm. The opening need not be fully aligned before a piece starts to drop. The front grip is Ø34, ending 28.1 above the backing, with the stationary head reaching 35.7. The hub and tray have only been checked geometrically.

## Hardware for one shared stand

- One [8 mm diameter × 30 mm shoulder screw, M6 end](https://accu-components.com/us/metric-socket-shoulder-screws/10477-SSH-M6-30-12-9), one standard M6 nut about 5 high, and two [6.4 × 12 × 1.6 washers](https://accu-components.com/us/metric-flat-washers/495909-HPW-M6-V3-4-6-Z). Select the front washer by measurement.
- Two [608-2Z shielded bearings](https://www.skf.com/ca/en/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-608-2Z), nominally 8 × 22 × 7. Check a hand slip fit on the actual screw before fitting the rotor.
- [Two 8 × 11 × 1 shim washers](https://www.gobilda.com/2807-series-stainless-steel-shim-8mm-id-x-11mm-od-1mm-thickness-12-pack/) under the screw head. Adjust thickness to the measured stack. Check shoulder fillets, seating, and shield clearance. A shim can bind on a fillet.
- Four M3 × 14 socket screws and four M3 hex nuts, 5.5 across flats and about 2.4 high. Use a flat table, clamps or tape at the feet, callipers, feeler gauges, and a contrasting secondary catch bin.

## Print, assemble, and check

1. Start with stiff filament and a flat bed. A 0.10 mm layer height preserves nominal plate increments if the first layer is also 0.10. Keep the bearing seats, running faces, and thin blanks dense. The coupon has one, two, and three edge notches for nominal Ø22.00, 22.10, and 22.20 bores. Find a snug square fit without driving or splitting the part. The default rotor uses 22.10. Change the `fit` parameter in the source if needed. Avoid rescaling the entire wheel. The coupon does not test the rotor’s internal overhang.
2. Inspect the slicer preview at the rotor’s internal bearing shoulder, the backing relief, the horizontal ports, and the small convex blank boundaries. Use local removable supports if needed. Clear any bridges or first-layer flare, and measure blank dimensions. Keep the running faces dry and free of debris. Printed replicas approximate geometry only. Their weight, friction, restitution, and damage response may differ substantially.
3. Position both wedge cheeks beneath the deck with their long edges on the table and their tall ends uphill. Slip M3 nuts into the side slots and secure the deck through its four corner holes. Tighten evenly without bending the deck. Center the tray between the legs with its rear edge 7 mm ahead of the rear toes. Check the entire outlet above it. Restrain the feet inside the secondary bin. The open tray cannot guarantee containment.
4. Fit each bearing from its own side until its **outer** ring seats at the internal step, flush at the outer face. Apply any insertion force only to the outer ring. Center one M6 washer in the recessed seat. Lower the rotor over the seat. From the front, thread the shoulder screw through both small shims and both bearings, then through the seat washer and deck. Fit the rear washer and nut. Hold the socket and snug the nut gently. The shoulder must seat on the front washer. Only the inner rings may touch the washer or shims. There is no spacer between bearings. Inspect the nut and mark its position before use.
5. Nominal low gap = front washer thickness minus recess depth = 1.60 − 1.30 = 0.30. Nominal axial movement = shoulder length minus both bearing widths, 13.8 shoulder spacing, and upper shim thickness = 30 − 14 − 13.8 − 2 = 0.20. Check actual movement and low gap all around the rim, both unloaded and under a light turning grip. A 1.40 washer leaves just 0.10 before tilt and warpage. A 0.049 diametral shaft clearance across 20.8 mm can consume another 0.098 at the rim. Print tolerances can dominate those numbers.
6. Suggested screening targets are 0.10–0.25 axial movement and at least 0.15 clearance under and around the disc at all angles. These are engineering targets for this trial, unvalidated. Turn several full revolutions by the grip. Stop if the wheel rocks, rubs, sheds dust, binds, or moves the fastener. Correct the fits first. Never force a trapped blank.

## What to try

With the front face toward you, align a grip groove with the right-hand 0° rim tick. Load one flat blank with its long axis tangent to the wheel. Move your fingers clear and turn only the hub counterclockwise. Pause at +30° and record posture. With a verified single, continue slowly toward the +90° top opening. Watch for a hanging edge, rebound, and the actual count in the tray.

Repeat with **two adjacent blanks on edge** at the listed radii, then with a flat stack. Record each setup and whether it falls apart before motion. Stop on an observed pair at inspection and remove it by hand with the wheel stationary. Do not intentionally push it through the outlet. Rotate through all three pockets and both blank orientations. Include misses and failed placements in the log. Record the trial ID, pocket, blank dimensions, loading pose, rotation time, observed count at inspection, release angle, delivered count, and visible marks. This challenge can reveal a failure, but it cannot estimate normal feeding frequency.

## Why a second beam is worth testing

Both nominal pairs fit in the pocket. The closest inner radial margin is just 0.112 mm for #2566 and 0.471 mm for #10429. A pair shifted **0.12 mm radially outward** still fits, yet the centerline of the proposed beam passes between the two pieces. The finite optical spot, material transmission, and electronics would determine the actual signal.

Each Ø1.30 port pair follows a tangent at +30°. The optional second line runs parallel, 1.50 mm farther outward. Look through the holes or check alignment with a straight fine gauge on an empty stationary assembly. Remove the gauge before motion. Keep fingers and any future sensor mounts out of the light path.

The rigid projection check varied common radial position over 201 feasible points, whole-pocket angle from −2° to +2° in 0.5° increments, and beam height and radius errors independently by −0.2, 0, or +0.2 mm. These are 16,281 deliberately chosen combinations per shape, pose, and path. They are correlated cases, not reliability observations.

| Pencil-ray result | #2566 | #10429 |
|---|---:|---:|
| Edge pair missed by original line | 3,784 | 1,321 |
| Edge pair missed by outer line | 0 | 0 |
| Flat stack missed by original line | 0 | 0 |
| Flat stack missed by outer line | 266 | 241 |
| Flat single hit by either line | 0 | 0 |

The two lines complement one another in these fixed poses. Rotation of a blank within a slot, deformation, a half-seated piece, dust, and partial beam blockage need separate tests. A clear line does not establish an acceptable single.

## Evidence and regeneration

The verification files report individual connected, watertight STL checks, STEP reimport and volume comparisons, 210 pair checks in each 21-solid assembly, a continuous 360° disc envelope including nominal endfloat, a Ø1 geometric light path through the empty assembly, and a 61 mm vertical projection of the outlet through the stand. The tray is excluded from that projection. These are nominal geometric checks. Runout, clamp load, optical response, particle motion, and safe dispensing remain unvalidated.

The builder specifies both nominal shapes in `bench_270101_1701.py`, with local +X to the right, +Y uphill, and +Z out of the deck. The replicas are convex hulls of the two included synthetic vertex clouds. The numbers are geometry identifiers. Neither is a scan of a specific pill. The illustration overlays the paired placement rigidly at inspection and outlines the hidden outlet. It is not a motion prediction.

## Optional rebuild

Print files are ready to slice. No Python environment is required for those files. To modify the geometry, copy the package into a writable directory. Use Python 3.11 in a fresh virtual environment and run these commands there.

```sh
python -m pip install -r requirements_270101_1712.txt
python -B export_270101_1703.py
python -B dual_270101_1712.py
python -B optics_270101_1706.py
python -B diagram_270101_1712.py
```

The last command is optional. It draws the diagram with Arial if available and otherwise requests DejaVu Sans from Matplotlib. Outputs use local minute timestamps. Run each command at most once per minute in a given folder. Keep Python assertions enabled. Change the bearing seat diameter by editing the `fit` value in `bench_270101_1701.py`. Changing a shape requires updating its dimensions and corresponding vertex file together. The illustration’s labels assume the supplied dimensions.

The source, synthetic vertex coordinates, and empty observation log are included. No online data, external model files, or personal files are needed for the build. The listed Python libraries and their dependencies must be available for regeneration.


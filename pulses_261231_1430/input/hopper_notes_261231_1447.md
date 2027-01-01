# Matched hopper geometry and V-wing timing

[Geometry and minimum separations](hopper_specs_261231_1446.csv) · [Wing and cover coordinates](hopper_vertices_261231_1446.json) · [Registration and checks](../source/hoppers_261231_1445.py)

Each profile has two drive settings. Compare the two within the same row to estimate the effect of opposed wing motion. Compare different rows under the same drive setting to evaluate shape. These are proposed mechanical changes. The clearances below concern rigid parts in simulation.

| Profile | Change from the reference | What it tests |
|---|---|---|
| straight | Original straight 30 mm neck and 12 mm V opening | Reference |
| taper | Neck contracts from 40 to 30 mm across 28 mm | A gradual contraction and the prior revised outlet lands |
| shallow | Transverse slope 0.32 | A flatter seat for transverse capsules |
| steep | Transverse slope 1.10 | A steeper drop toward the slot |
| narrow | 10.5 mm gap | Stronger orientation constraint |
| wide | 15 mm gap | More clearance to tip through |
| lifted | Wing bottom rises from 45 to 49 mm | Additional room for tilted capsules or pairs under the wings |
| fan | Gap increases from 12 to 20 mm along the shelf | Less support near the downstream end |
| raised_cover | Cover entrance rises from 51 to 57 mm | More vertical space at the wing exit |
| skew_cover | Leading edge cut diagonally from y = −40 on the left to −34 on the right | Make one end of a crosswise capsule contact the wall first |
| bevel_cover | Replace the bottom of the vertical wall with a slope from (y, z) = (−40, 61) to (−32.5, 49.2) | Give a crosswise capsule a sloped surface to slide along |
| fan_bevel | Combine the widening slot with the sloped cover | Interaction between two independent relief changes |

Distances are in millimeters. Positive y points toward the drum. The V wings extend from y = −69.95 to −43.25. Their outer edges are at x = ±15.45. The top surface rises away from the inner edge at 0.67 mm per millimeter unless changed above. Within each wing the top is one plane. The inner edge is 3 mm thick. All cover changes meet the unchanged downstream cover at y = −30 and z = 48.6. The tapered neck also uses the preexisting tapered design's adjusted neck lands and seals. Thus it compares the entire neck assembly.

## What stays fixed

The common H24 stairs have five periods over 45.425 mm, 9.085 mm pitch, 2.7 mm tooth relief, and 6 mm nominal rise. The right profile is shifted back half a pitch and clipped at both ends. Each side moves opposite the other at 18 Hz. For phase θ, the left displacement is y = 2.7 sin θ and z = 1.25 cos(θ − 115°). The angle is a phase parameter.

The left wing follows the left stair multiplied by a smooth pulse rising from zero to 0.8 and back to zero over two periods, or 111 ms. The right wing either follows that movement or mirrors it about rest in both dimensions. The 12 mm reference opening is a transverse gap and remains constant. The controller can start a pulse after 250 ms, more than 280 ms after the last pulse start, when at most two centers lie below z = 44 and upstream of y = −21.675. It checks every 2.5 ms. This is ideal count feedback. Equal controller settings may yield different pulse counts as capsules move. No separate shaker is applied.

## Geometry checks

* The generator found 12 distinct collision geometries. Within every pair the serialized collision coordinates were identical. Only the right wing's motion group changed. The opposed reference matched the complete original START geometry and motion, including both partial teeth.
* The clearance check bounds every possible stair translation by ±2.70 mm horizontally and ±1.25 mm vertically. The wings use ±2.16 and ±1.00 mm. Each part gets its entire motion envelope, including the drum's full radial sweep. These independent bounds are conservative. The check excludes adjacent segments rigidly sharing the same stair.
* Smallest nominal separations were 0.20 mm between stair and fixed ledge, 0.55 mm between wing and side wall, and at least 1.09 mm from wing to cover. Wing-to-moving-stair separation was at least 10.89 mm, or 14.89 mm for the lifted version. Manufacturing tolerances, flexure, friction, and tilted capsules could still cause interference.
* For the stock solver, synchronized wings share group 3, while opposed wings use groups 3 and 4. This can affect summed normal forces in the warning detector. Compare pressure using the same force grouping when available. A wing remains in its drive group while parked.

From the study root, run `python3 source/hoppers_261231_1445.py` to validate and export new coordinate tables. Importing the module only registers geometry. It exposes `PAIRS` with synchronized first and opposed second, the flat list `HOPPERS`, the specifications `SPECS`, and `validate_hoppers()`. For full geometry use `engine.shape(name, 'H24')`. The JSON lists the changed cover and wing solids. The neck comes from the existing generator.

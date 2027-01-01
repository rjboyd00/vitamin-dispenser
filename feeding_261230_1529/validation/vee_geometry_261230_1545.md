# V mouth and slot

[Scaled comparison](vee_mouth_261230_1545.pdf) · [PNG](vee_mouth_261230_1545.png) · [Drawing script](vee_section_261230_1544.py)

The mouth is the distance between the upper ends of the two 45° slopes. Their included angle is 90°. The 2.80 mm bottom slot is the gap between the two moving elements. The mouth can terminate in flat ledges or extend upward with a 2.40 mm vertical wall on each side.

| Insert | Nominal maximum diameter | +0.30 mm mouth | +0.80 mm mouth | +1.50 mm mouth |
|---|---:|---:|---:|---:|
| H22 | 7.60 | 7.90 | 8.40 | 9.10 |
| H24 | 8.56 | 8.86 | 9.36 | 10.06 |

The additions apply to the full width. Thus, a centered maximum-diameter capsule has 0.40 mm per side with +0.80 mm and vertical side walls. At the same width with flat shoulders the side gap remains open above the rim. These clearances are nominal and do not include tolerances.

The drawing takes its dimensions from the slow geometry and represents one aligned pair of teeth held level. In a transverse section through the cylindrical part of the capsule, the center lies a distance of radius times √2 minus half the lower slot above the inside bottom corners. For size 00 this is 4.65 mm. The two contact points lie 3.03 mm to either side of the centerline. The center is 1.37 mm above the rim. The raised walls extend about 1.03 mm above the center. In motion the two halves alternately rise and fall, and the capsule can tip. The fast design also staggers the teeth by half a pitch, so they do not present this symmetric section at every position.

[Solid clearance bounds](vee_bounds_261230_1544.csv) · [Test script](vee_clearance_261230_1543.py) · [Projection test details](movement_261230_1536.md)

All 52,280 directed moving-piece comparisons against other modeled solids passed over both inserts and all 14 moving designs in the V panel. The minimum guaranteed separation was 0.20 mm. The two stationary controls add no moving pieces. The check covers rigid geometry only. Capsules can still be pinched, and print tolerances can consume these gaps.

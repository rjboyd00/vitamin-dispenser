# The same 16 capsules with two tooth patterns

[Watch the full replay](offset_rails_261231_1445.mp4) or [view a still](offset_rails_261231_1445.png). At **14 seconds of playback**, watch the rear of gold capsule 8 lift in the left panel. Playback slows to one quarter speed from simulation time 7.60 to 10.20 seconds.

| Selected BI1 layout, seed 155614 | A · aligned | B · shifted |
|---|---:|---:|
| Pink rail shift toward the bottle | 0 mm | 4.26 mm |
| Single exits in eight turns | 5 | 8 |
| Capsule IDs in exit order | 0, 1, 4, 5, 2 | 0, 1, 4, 5, 10, 13, 3, 7 |
| Shelf pulses | 5 | 14 |

**The last three misses in A were at the drum entrance.** Ten capsule centers remained in the stair zone on every one of the 1,483 samples from 12.625 to 20.035 seconds. Capsule 8 was farther forward, outside that count. Its center moved within a 1.02 mm longitudinal range. Its median tilt from horizontal was 43.7° (range 38.2° to 46.8°). It never seated. The video shows where the blockage persisted. Determining the load on each contact requires separate analysis.

The illustration was chosen for its clear difference in outcomes. The adjacent BI1 seed 155613 gave A eight singles and B seven. This pair alone cannot establish which design is more reliable.

## What changed

The blue rail has eight pitches along 45.425 mm. Each pitch is 5.678125 mm. B shifts the matching cuts on the pink rail upstream by 75% of one pitch, or 4.258594 mm. The ends are clipped to the same length, leaving partial teeth at both ends. Insets separate the two inner profiles vertically to show the cut locations at zero displacement.

Both designs use the same 16 initial capsule poses, opposing 18 Hz rail motion, 115° orbit parameter, 12 mm shelf opening, and pulsed opposing shelf wings. The ideal count sensor permits a new pulse with at most two capsule centers below 44 mm and upstream of the ramp. Pulse histories differ because occupancy changes. The ideal sensor and clutch, simulated 23.06 × 8.34 mm capsule, and contact model still require physical validation.

## Replay checks

- [Trace capture](pitch_capture_261231_1443.py) reran the two designs at a 12.5 µs solver step and checked 121 fields for each of 16 commands against the [spacing archive](../results/spacing_261231_1439.csv). Every field matched. Initial capsule poses and rail displacements were identical.
- [Saved histories](pitch_layout_261231_1443.npz) contain 4,008 snapshots per design, 5 ms apart. Columns contain time, drum angle, 16 center and axis pairs, and forward and vertical displacements for the four moving groups. Turn-end indicators use solver rows. The last sampled positions precede the last turn end by about 4 ms.
- [Renderer](offset_rails_261231_1445.py) uses the recorded poses with projected inner rail profiles, a drum section, and an end view limited to the feeder. Highlighted capsules are drawn on top for tracking. Apparent overlaps can arise in projection.
- To render again from the saved histories, run `../../Isetta_261216_1203/.venv/bin/python offset_rails_261231_1445.py --video` from this folder, with FFmpeg on the path. Use a fresh timestamp to preserve the existing movie. The H.264 video was decoded to check all 1,591 frames at 50 frames per second. Midpoint and ending images were inspected.

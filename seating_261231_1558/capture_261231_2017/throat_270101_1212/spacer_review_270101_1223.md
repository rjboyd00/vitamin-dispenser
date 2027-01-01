# One drum with interchangeable spacers

**Keep the common drum for the next design. Give the rotating pocket its own length and depth limits.** The stationary spacer alone cannot stop a tablet moving underneath it. For the 9 mm round proxy, an L-shaped plug excludes a second complete tablet inside the nominal pocket. A tablet standing on edge or a follower straddling the opening can still prevent the gate from closing.

[Watch the first tablet slip under the spacer](spacer_motion_270101_1213.mp4) · [Compare three gate positions](shelf_270101_1221.mp4) · [See the dimensions and four mesh files](../spacers_270101_1211/plugs_270101_1216/fit_270101_1218.md)

![Three starts with a 9 mm round tablet](shelf_270101_1221.png)

## The fixed upper spacer

The fixed stop slips over the downstream wall and blocks the far end of the inlet above the purple forks. The exposed nominal length along the shaft is pill length plus an assumed 1.20 mm. A 9 mm round tablet leaves 10.20 mm open and blocks 14.55 mm. The forks have 0.60 mm vertical clearance. The hook has ±0.30 mm play, and needs an external restraint. The [setup drawing](../spacers_270101_1211/assembly_270101_1215.md) shows both lengths.

The video replays the same five initial poses in two models at 125 microseconds per step. At 1.25 seconds the blue tablet occupies +2.62 to +11.74 mm along the shaft, entirely beyond the stop face at −2.175 mm. The gold tablet spans −10.51 to −1.31 mm. Two centers cross the output plane only 1 millisecond apart. The full inlet gives five crossings. The same start at 250 microseconds gives four and zero, respectively. At 62.5 microseconds neither simulation resolved. This clip illustrates a possible path. It does not estimate how often it occurs.

## The rotating L-shaped plug

The second piece sits on the existing pocket floor and turns with the shaft. Its tall end blocks migration under the stationary stop. Its shelf raises the floor from 12.95 to 17.163 mm for the 9 × 3.6 mm round and to 16.363 mm for the 15 × 7 × 4.4 mm triangle. The drum, staircase, spring forks, drive, and housing stay common. The models assume perfect attachment and unchanged rotor inertia.

**Stationary mockups only.** Neither plug has a retainer. Its smallest unintended modeled clearance is 0.146 mm. Print error and movement could consume that. No printing, material calibration, physical testing, or dosing validation has taken place.

## Fresh starts for the 9 mm round

Each row uses the same 20 new five-tablet starts, a single requested release, and a 62.5 microsecond solver step. The four count columns immediately after the design sum to 20. Stalls and strict passes are subsets.

| Hardware | Zero exits | One exit | Multiple exits | Unresolved | Stalls | Strict passes |
|---|---:|---:|---:|---:|---:|---:|
| Stock | 2 | 2 | 15 | 1 | 2 | 0 |
| Fixed stop | 3 | 4 | 12 | 1 | 3 | 0 |
| Fixed stop and L plug | 8 | 10 | 0 | 2 | 8 | 0 |
| L plug alone | 7 | 12 | 0 | 1 | 5 | 0 |

On the 17 starts where both the fixed stop and the combined design resolved, the stop alone gave 10 multiple releases and 3 stalls. The combination gave zero multiple releases and 8 stalls. At 125 microseconds, 14 starts resolved for both, with 10 versus zero multiple exits and one versus five stalls. The two step sizes reuse the same starts. The combined hardware passed all checks on 2 of 20 at 125 microseconds and 0 of 20 at the finer step. Treat this as exploratory evidence only.

In all eight finer-step combined-design stalls, the lowest tablet found at the pocket projected 2.74–4.32 mm above the 22 mm radius at the turn command and lay 42.8–90° from flat. Of ten single exits, five failed the follower check, and five exceeded the 0.25 mm overlap warning earlier in the feed. Contact overlap is a numerical warning and does not establish damage.

**Gate position as an interlock.** I replayed 320 of the fresh trials and verified their saved outcomes. The existing target is a 3.30 mm gap. Requiring a gap below 3.50 mm at 1.58, 1.59, and 1.60 seconds would have inhibited all eight stalls and all five follower failures in the 18 resolved round-tablet attempts with both pieces. Five attempts remain, each with a single exit and an earlier overlap warning. Under-reading the gap by 0.10 mm would have admitted one stall. This is an assumed bias sensitivity check on recorded motion. The test does not model recovery after inhibiting the turn. A closed gate by itself is insufficient. With only the fixed stop, six of ten allowed turns still had multiple exits.

[All counts](totals_270101_1221.csv) · [Pairwise counts on shared resolved starts](pairs_270101_1221.csv) · [Gate sensitivity](interlock_270101_1221.csv) · [Per-start observations](gate_270101_1221.csv.gz)

## Cross-shape screen

I tried 25 model geometries. The 23.06 mm capsule leaves only 0.49 mm for the block. The 25 mm fish-oil model exceeds the nominal axial slot by 0.25 mm before clearance. I ran stock controls for both but excluded them from comparisons because the present hook needs 4 mm of block. Width, height, and orientation can still make some of the 23 remaining models unsuitable.

The screen used 23 geometries × four starts × three fill levels × six hardware configurations × two step sizes, plus 48 stock-only runs for the longer models. These 3,360 runs are separate from 640 fresh runs for the round and triangle. The screen used the two contact surfaces of the upper block. Fresh runs included its upper tabs and hook too. The two loads in the fresh comparison were five and two identical pieces. A separate check of the last remaining tablet is in the initial screen. No sensor uncertainty is built into these exit counts. The output is based on unique body centers crossing the simulated detector plane.

| Five-tablet trials at 62.5 microseconds | One exit | Multiple exits | Unresolved | Stalls | Strict passes |
|---|---:|---:|---:|---:|---:|
| Stock | 7 | 28 | 33 | 14 | 0 |
| Upper stop | 13 | 16 | 36 | 16 | 0 |
| Upper stop and rotating end block | 13 | 11 | 35 | 21 | 0 |
| Upper stop and L plug | 21 | 3 | 34 | 22 | 1 |
| Upper stop and L plug with guides where possible | 23 | 0 | 35 | 22 | 1 |
| Guided L plug without upper stop | 26 | 0 | 34 | 19 | 1 |

Each row has 92 attempts. Only 51 resolved for both the stock and upper stop. Among those 51, nine showed multiple exits only in stock, two only with the upper stop, and eleven in both. Large numerical losses and four starts per model preclude reliability claims. A solver interruption, including penetration exceeding 0.75 mm or excessive velocity, is unresolved. A strict pass requires correct seating and identity, follower clearance through the first 45°, full rotation, one exit, and no escape, prolonged opposing forces, or overlap warnings. Stalls mean the drum ended more than 2° away from a half turn. Exit counts do not require a strict pass.

## What fits if the drum is closed?

[The full and shortened slot](../span_test_270101_1212/fit_notes_270101_1214.md) · [Floor, side guides, and opposed triangles](../span_test_270101_1212/shelf_notes_270101_1218.md)

The static library has 12,684 distinct proxy meshes including 12,502 distinct registry geometries from 12,505 registry IDs. At 0.20 mm nominal clearance the search placed two copies of 4,371 catalog shapes in axially shortened slots and 309 with the additional floor rule. A wider orientation search at tighter margins found eight opposed triangles even with the guide rule. The guided geometry therefore cannot guarantee one-at-a-time selection across the library.

**Additional all-orientation bound.** The earlier volume and pose screen left the 9 mm model unresolved. The [center separation analysis](capacity_270101_1220.py) establishes that two complete copies of this ideal rigid model cannot occupy the shelf pocket. For a deliberately conservative hand check, tablet 2074 contains a centered ball of radius 1.79 mm. It also contains a disk of radius 2.89 mm in its face plane thickened by balls of radius 1.55 mm. Both inner shapes fit within every plane of its convex hull.

Inside the closed 22 mm radius pocket between end discs, each 1.55 mm ball center must clear both the raised floor and the plug. A center is within 5.74 − 1.55 mm of the middle across the slot, inside the 4.58 mm shelf half-width. It also clears the 0.175 mm gap at the near end, and lies between heights 14.50 and 20.45 mm, within the plug's straight walls. The center of the disk can therefore move vertically by at most 22 − 17.16346 − 2 × 1.55 mm. The vertical projection of a disk radius is at most half that range. Either horizontal half-projection must exceed 2.75 mm. These constraints bound the separation of two tablet centers along the three axes by 2.88, 1.60, and 1.26 mm. Even the diagonal is below 3.53 mm, less than the 3.58 mm required by the central balls. This bound applies to complete containment. A partial second entry, deformable pill, or sequential release remains possible.

The [per-mesh calculation](capacity_270101_1220.csv) uses the flared wall slope, several possible inner ball radii, and inward numerical margins. It excludes a second complete copy on 817 additional shapes with demonstrated single placement, beyond 232 excluded by volume. These checks rescale an insert for each mesh. They do not give the number of interchangeable sizes required. Unresolved shapes remain unknown.

[Earlier drum and sliding-floor comparison](../recovery_270101_1201/findings_270101_1209.md) · [Earlier sliding-floor videos across 22 shapes](../shapes_270101_1203/compare_270101_1203.html)


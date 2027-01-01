# Pre-aligning the next capsule

**Keep the original track as the passive control.** The deeper U sometimes formed a longer line of capsules, but it left the drum empty more often. The V brought capsules closer to the drum, where it stalled on 24 of 82 turns. Neither variant improved the number of starts producing two clean turns.

When the first capsule was seated, two clean turns followed in **24 of 26** cases with a second capsule aligned directly above it, versus **14 of 48** without one. This exploratory association suggests testing a way to maintain a short line. It does not establish what would happen if the mechanism actively oriented the second capsule.

![Two views of the first loading pause of size 00 seed 7101](groove_views_261230_0147.png)

In this example the track held a pair. Two tilted capsules above the V seat almost coincide in the upper view and separate in the lower one. The U channel was empty above the seat at the pause and refilled for the next turn.

## Matched results

| Chute | First clean / 48 | Two clean / 48 | Turns | Clean | Empty | Stall | Pinch flag | Lowest center above 37 mm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Track | 30 | 18 | 92 | 52 | 35 | 5 | 5 | 34 |
| V taper | 21 | 7 | 82 | 30 | 27 | 24 | 25 | 1 |
| Deep U | 22 | 13 | 92 | 37 | 48 | 6 | 5 | 48 |

Clean means one exit, completed motion, and no opposed-force flag of 0.5 N or more for at least 10 ms. Flags overlap stalls. Each variant had one completed single exit with a flag. No double exits were observed. Stalls ended their sequence, so compare two clean turns per start first. Against the track, U gained two clean turns on six packs and lost them on 11. V gained them on five and lost them on 16.

| Chute | Lowest aligned | Second aligned | Third aligned | Fourth aligned | Seated | Queue ≥2 | Queue ≥3 | Queue ≥4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Track | 32 | 16 | 12 | 9 | 30 | 12 | 1 | 0 |
| V taper | 21 | 9 | 10 | 11 | 21 | 6 | 3 | 0 |
| Deep U | 23 | 14 | 10 | 10 | 23 | 8 | 2 | 0 |

The alignment table uses only the **48 matched first pauses** per chute. Including later attempts, the track, V, and U had at least three in line at 2/92, 5/82, and 7/92 pauses. Long lines did not guarantee a clean exit. In U, BA1 seed 7101 turn two had four in line, one exit, and 130 ms of opposed force.

## What changed and how the counts were checked

- Six capsule models (BA1, BF1, BH1, BI1, BJ1, and size00) used the same eight seeds, 7101–7108. The 48 initial packs repeat across chutes. The 92 track turns also appear in the earlier fresh runs. All common track fields matched, and each variant had the same initial pose signature as its corresponding control. The illustration replays matched the recorded rows and add no trials.
- Only the height at which the two X walls begin widening changed. It was 37 mm for the track, 27 mm for V, and 44 mm for U, all measured above the axle. The channel width was 8.85 or 9.75 mm depending on drum size, widening to 32 mm at 52 mm height. The bottle, Y guides, pocket, shaking, and 560 ms loading pause were unchanged. Neither extra rake nor restraint was fitted.
- We ranked capsules by center height at the end of each loading pause. Aligned means within 15° of the shaft. A queue begins with the lowest capsule fully seated by the model's 0.05 mm tolerance. Consecutive aligned centers must lie over the straight channel footprint below 45 mm height. To exclude side-by-side capsules and large gaps, we added a spacing check after seeing those cases. Each subsequent vertical step must be 0.75–1.25 capsule diameters. Changing this interval to 0.65–1.50 or 0.85–1.15 left every two-capsule count unchanged.
- In the [queue log](queues_261230_0148.csv), queue includes the spacing check and aligned_prefix records the earlier count before that check. The original simulation rows call the earlier count queue. Use the [eight-seed summary](groove_counts_261230_0147.csv) for corrected counts and angle medians. Results reflect ideal rigid capsules in simulation. The contact mechanics and feed rates remain unvalidated on hardware.

[First four seeds](groove_cycles_261230_0142.csv) · [Next four seeds](groove_cycles_261230_0144.csv) · [Simulator](grooves_261230_0140.py) · [Counts](counts_261230_0143.py) · [Spacing check](spacing_261230_0144.py) · [Snapshot replay](snapshot_261230_0145.py) · [Drawing script](drawing_261230_0145.py)

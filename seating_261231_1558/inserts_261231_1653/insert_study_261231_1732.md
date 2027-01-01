# How many single-pill pockets do we need?

**For a first prototype, build one adjustable cassette with two locking walls and seven indexed floor depths.** The same drum could carry the cassette for every size. A stepped floor mechanism could provide all seven positions without loose inserts. These counts describe internal cavities. Designing and building the locks, lid, and follower gate remains separate work.

[Download the offline selector](pocket_view_261231_1732.html) · [Pocket sizes](pocket_sizes_261231_1731.csv) · [Assignments for every shape](pocket_assignments_261231_1731.csv.gz) · [Host and interference checks](host/host_261231_1656.md)

| What changes for each bottle | Proven lower bound | Sizes shown to suffice numerically | Allowed span error |
|---|---:|---:|---|
| Swap an entirely fixed rectangular insert | 24 | 45 | Only the listed spans checked |
| Adjust length and swap a fixed cross section | 13 | 19 | Only the listed spans checked |
| Adjust length and width, with tight depth control | 5 | 5 | One depth needs ±0.005 mm in this construction |
| Adjust length and width, with six floor positions | 5 or more | 6 | ±0.075 mm on every span |
| Adjust length and width, with seven floor positions | 7 | 7 | ±0.10 mm on every span |

The two fixed-family minima are unresolved. The [lower bounds](lower/bounds_261231_1730.md) use explicit two-copy placements. The [upper bounds](verify_table_261231_1726.py) check a specific assignment for every row. The model includes all 12,684 distinct rigid meshes, covering the 12,717 mass cases. A mass change cannot affect static containment. The numerics assume exactly one geometry in each bottle.

## What to build first

Use nominal depths of **1.90, 2.30, 3.10, 4.00, 5.80, 8.20, and 11.70 mm**. The first two are assigned to only six shapes. A five-position test fixture starting at 3.10 mm retains 12,678 of the 12,684 existing assignments at ±0.10 mm. To cover the full catalog at this tolerance, include both shallow positions. Catalog frequency has no direct relationship to how often anyone takes these products.

| Example mesh | Row | Length × width × depth, mm, using seven floors |
|---|---:|---|
| 9 mm tablet used in the four-exit replay | 2074 | 9.70 × 9.70 × 5.80 |
| Men's multivitamin proxy | 473 | 19.70 × 8.70 × 8.20 |
| Beetroot I1 | 12519 | 23.70 × 9.00 × 11.70 |
| Fish oil example | 3661 | 25.70 × 9.20 × 11.70 |

The selector shows aligned projections of the vertices. The longest span runs along the shaft, the middle one across the drum, and the shortest radially. For 1,061 shapes this exchanges the source width and thickness axes. The upstream mechanism must produce that orientation. A real product may differ from its reference mesh. The table supplies test dimensions for the models only.

The seven-stop envelope reaches 29.8 × 21.2 × 11.8 mm at maximum span. The original H24 drum has 24.75 mm between end discs. A radius of 30 mm is a starting point for a larger assembly. Recut the guides and check the full swept volume. The original rails intersect the end discs, and the existing solver excluded hardware-to-hardware collisions.

## What was checked

1. The smallest allowed box must clear a centered, aligned pill by at least 0.25 mm per face. The errors on finished dimensions include play, cover motion, and manufacturing variation. No printer accuracy was assumed.
2. The largest allowed closed box must exclude two complete copies at arbitrary poses. Every allowed pose must put the box center strictly inside the pill. Two rigid copies would then overlap there. First an inscribed ellipsoid supplies a conservative test. For harder cases the calculation bounds translations with vertices and checks the face planes of a reflected inner hull. Numerical subdivision rejects unresolved orientations. This is a sufficient floating-point exclusion test. An inconclusive candidate provides no evidence that two pills fit.
3. The [five-depth argument](depth/depth_261231_1705.md) uses disjoint thickness intervals and a constructive cover. The [seven-depth result](depth/seven_261231_1715.md) uses actual paired placements at the large ends of the tolerance ranges. It resolves the earlier open question at ±0.10 mm. Several witnesses depend on very small gaps or modeled facets.
4. For fixed inserts, the [search](refine_261231_1721.py) adds pocket sizes based on rows that are difficult to cover. Optimization over a limited candidate pool cannot establish the global minimum. The current tables use fixedpass4best_45_261231_1730.npz and slidepass5best_19_261231_1724.npz. The [assignment exporter](catalog_check_261231_1718.py) rechecks both after rounding internal spans up to 0.001 mm. Three decimals identify the evaluated geometry. They do not specify achievable printer accuracy.

## Reproduce the checks

From this directory, run the following with Python 3.11, NumPy, SciPy, and a C++17 compiler. The verifier builds fresh libraries in a temporary folder and checks the saved records and the lower bounds. It needs the sibling library directory. The macOS run used Python 3.11.15, NumPy 1.26.4, and SciPy 1.17.1.

~~~sh
python3 reproduce_261231_1731.py pocket_assignments_261231_1731.csv.gz
~~~

The full campaign and its saved trials concern earlier feeder designs. The pocket assignments here are a separate static study. No dynamic or physical validation of this cassette has been performed. The next test is a transparent, unpowered pocket with inert dimension-matched blanks. Check the smallest and largest actual spans, try a second blank at the lid, and measure partial seating, follower intrusion, and release. A sealed rectangular cavity is essential. A curved lid or extra recess can defeat the capacity calculation.

# Pocket explorer

Open [the standalone inspector](pocket_explorer_261229_2347.html) directly in a web browser. It works offline. Start with the upright pair, switch to three core drums or the eight-drum set, and enter an identifier such as `kr201603652` or type three dimensions in millimeters. Selecting a row in the comparison reveals its clearances. To browse the trial inputs use the sample filter near the bottom.

| Drum set | Screened entries assigned | Selection rule |
|---|---:|---|
| Two upright pockets | 5,261 of 24,091 | Rank U028 and U051 directly, with U028 first on a tie |
| Three core pockets | 7,622 of 24,091 | Rank R71, U051, and A150 together |
| Eight pockets | 12,889 of 24,091 | Keep a core match, then consider the five additional pockets for unmatched entries |

The upright pair and the core trio are independent choices. The pair assigns 3,589 records to U028 and 1,672 to U051. The same record can be assigned to another drum when the selected set changes.

The amber shape is the rectangular envelope used by the static screen. The preview shows two perpendicular sections at one scale. It omits the curved bore and mouth flare. The code separately checks that the upper corner is within 22.30 mm of the shaft axis. When there is no match, the preview shows the smallest clearance score for diagnosis. That candidate still fails the screen. The guide gap is shown as a fixed design dimension. The screen does not model the approach path, drum angle, or repeated release.

The 25,041 embedded rows are reduced to the 24,091 retained by the study. The 32 design, 64 evaluation, and 48 upright-pair tags identify trial inputs. With the upright pair selected, choose its sample in the sample filter and then select either U028 or U051. Each has 24 sampled shapes. The trial tag preserves its original drum when other sets are selected. These are geometry classifications with no performance estimates. The browser computes the second-stage exclusions, static tests, and assignments locally. There is no remote lookup, account, or stored user input.

The [Node check](node_check_261229_2347.json) compares the JavaScript running outside a browser with the Python reference. It checks every filter status, 192,728 individual pocket decisions, and 72,273 assignments. The browser layout has not been visually tested. To regenerate the HTML in the original folder structure, run `python build_explorer_261229_2347.py` in the simulation environment with Node on the system path. The generator reads the layout template, the Python scripts in the adjacent source directory, the two reference tables in the adjacent refs directory, and the extracted registry in the adjacent library directory. A rerun in a new minute creates a separate timestamped file.

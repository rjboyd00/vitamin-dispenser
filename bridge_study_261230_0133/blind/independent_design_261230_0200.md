# Independently design and simulate a bottle-fed vitamin dispenser

Act as the mechanical designer and simulation engineer. Develop your own design, build an inspectable three-dimensional model, run physical simulations, and use the evidence to choose the next prototype. Do as much as you can in this session. I want a result I can independently reproduce before printing.

## Work blind

Work in a fresh project with no access to other teams’ work on this dispenser. Use only this brief, public references, and your own generated files. Skip prior conversations, memories, local designs, shared project searches, and comparison results. If you have already seen a competing design or its results, disclose that before presenting your work as independent. Keep your files local.

## What the device should do

- An ordinary vitamin bottle attaches upside down. One bottle holds one product at a time. The user chooses a daily count. The machine should release one intact piece per dispensing action, verify delivery, and repeat until the requested count is reached.
- Aim for an open-source device a hobbyist can print and assemble with accessible hardware. Use a single-pocket rotating drum as the core concept to investigate. Choose its geometry, orientation, drive, feed mechanism, and controls yourself. Include a substantially different concept if you think it could outperform the drum.
- Cover a broad range of real tablets, hard capsules, vitamins, and softgels with as few interchangeable parts as practical. Show whether one geometry works, where it fails, and how much coverage each additional cassette buys. Include guides and bottle adapters in the parts count. Explain how a user selects the right setup.
- Treat an extra exit, damage, and an uncertain count as serious failures. Explain how the device detects trouble, stops safely, and avoids repeating a delivery after a jam or power loss. This is a mechanical prototype study. Use inert substitutes for any proposed physical tests.

## The design question

Can a groove pre-orient a line of randomly arriving capsules and transfer just the first capsule into the pocket while the rest wait? Show what happens to the next two or three during loading, separation, closure, discharge, and refill. Find out whether a well-aligned line actually helps repeated dispensing. Include a simpler feed without deliberate pre-orientation as a control.

Before picking dimensions, sketch competing approaches and predict how each could fail. Ideas to challenge include changing the drum angle, shaping the funnel and pocket together, moving the drum along its shaft or vertically while loading, using an integrated agitator or sweeper, and using a stationary or moving grooved guide. Select informative comparisons. You can reject any of these ideas on evidence.

## Ground the model in real objects

Build a small, traceable library, then expand it as resources permit. Include short and long capsules, small round and thin tablets, beveled, diamond, and elongated tablets, a large multivitamin, and a fish-oil softgel. Look for specific versions of dapagliflozin, ezetimibe, Zoloft, Adderall, and GNC men’s multivitamins. Separate formulations and markets. Use official product information, measured datasets, or manufacturer drawings. Cite each source beside the dimensions it supports.

Record length, width, thickness, whole-piece mass, shape, and confidence. Distinguish active ingredient strength from total mass. Label missing dimensions and physical properties as assumptions, test plausible ranges, and identify products you could not verify.

## Build and test

1. Model the bottle, adapter, chute, moving parts, clearances, and outlet together. Start with a randomly packed inverted bottle, including full, partly depleted, and nearly empty cases. Let the pile settle under gravity. Preserve its state across successive cycles. Use the same initial packs across variants when physically possible.
2. Run three-dimensional contact dynamics with realistic shape approximations and finite actuator limits. Check for unrealistic overlaps, tunneling, geometry gaps, initialization artifacts, and solver warnings. Repeat selected successes and failures with a smaller time step and varied friction, dimensional tolerances, and drive settings. Explain what a rigid simulation can tell us about flexible shells and damage.
3. Count distinct whole pieces crossing the outlet, including late falls. Track empty attempts, multiple exits, stalls, pinches, interrupted cycles, and recoveries separately. Define each criterion before ranking variants. Compare requested versus delivered counts over successive cycles. Keep any sensor or controller limited to information a real device could observe.
4. Iterate on failure cases and evaluate the selected design on fresh starts and unfamiliar profiles. Report raw counts, denominators, uncertainty, and paired comparisons. Keep exploratory runs separate from held-out results. If compute is limited, prioritize a trustworthy smaller test, save the run instructions, and state what remains untested.

## Deliver and freeze

Lead with your recommendation, the strongest evidence against it, and the smallest useful bench test. Include editable parametric geometry, printable candidate parts where feasible, an assembly view, and an illustrated or animated handoff from an actual run. Provide simulation source, environment and run instructions, input tables, seeds, per-cycle data, and representative success and failure traces. Separate executed tests, engineering estimates, and proposals. If you cannot run a tool, say so explicitly.

Save a dated snapshot of the design, cassette selection rule, settings, scoring definitions, and results before viewing anyone else’s benchmark or design. Preserve that version for a later independent comparison.

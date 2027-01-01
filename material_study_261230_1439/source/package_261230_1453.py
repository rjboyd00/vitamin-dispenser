"""Assemble the verified material experiments and their frozen inputs."""
from analysis_261230_1449 import *
import zipfile
from hashlib import sha256

def latest(pat):
    return str(sorted(ROOT.glob(pat))[-1].relative_to(ROOT))

def package():
    moment=stamp()
    report=latest('surface_selection_*.pdf')
    suffix=Path(latest('analysis/summary_*.csv')).stem[len('summary_'):]
    rows=[s for tag,spec in matrix().items() for s in checked(tag,spec)]
    numbers=totals(rows)
    stock=Counter(len(p['q']) for p in SCREEN+HOLD+NEW)
    n,nunique=audit_archived()
    assert len(rows)==9024 and len(set(s['signature'] for s in rows))==288
    assert numbers['multi']==0
    counts=Counter(s['batch'] for s in rows)
    resultstamp=latest('validation/bounce_*.csv')
    readme=ROOT/f'readme_{moment}.md'
    body=f"""# Surface selection for the bottle-fed dispenser

Open the [four-page report]({report}) and [dimensioned contact diagram](geometry/contact_zones_261230_1443.pdf). The [summary](analysis/summary_{suffix}.csv), [matched differences](analysis/contrasts_{suffix}.csv), [comparison of the two leading surfaces](analysis/head_to_head_{suffix}.csv), [friction sweep](analysis/sweep_{suffix}.csv), [resolution check](analysis/resolution_{suffix}.csv), and [profile table](analysis/profiles_{suffix}.csv) hold the counts behind them.

**Prototype decision.** Compare a hard surface, bare thermoplastic polyurethane (TPU), and a recessed damping layer with a smooth face. Start with inert filled capsule blanks. Measure the completed stack. A candidate should give low rebound without more drag, empty turns, or motor stops. The simulations vary effective contact laws at an unchanged nominal surface. No filament, print orientation, adhesive, or substrate has been validated. This is a pre-print design screen for long hard capsules.

## What ran

The discrete element method (DEM) study used {len(rows):,} simulated starts and {numbers['turns']:,} attempted commands. The same 288 simulated starting configurations were deliberately reused across settings. They include {stock[16]} piles of 16 rigid capsules and {stock[15]} of 15. Each pile contains a single profile. No turn had multiple exits. That observation does not extend to other sizes, tablets, softgels, physical hardware, a retail bottle, or unattended use. Stops terminate a run. Do not pool all arms to estimate reliability.

| Batch | Starts | What differs |
|---|---:|---|
| screen | {counts['screen']} | Reference and three laws applied to individual zones and combinations on 48 piles at 25 microseconds |
| combos, hybrid | {counts['combos']+counts['hybrid']} | 42 further parameter or placement changes on the same 48 piles |
| compare | {counts['compare']} | Nine arms × 144 different piles × two steps, 25 and 12.5 microseconds |
| placement | {counts['placement']} | Seven follow-up placements or surface choices on those same 144 piles, 12.5 microseconds |
| friction | {counts['friction']} | Eight further settings on 72 of those 144 piles. Two settings and the hard reference come from compare |
| refine, faces | {counts['refine']+counts['faces']} | Matched resolution tests using 48 comparison piles. Other entries in the resolution table come from compare and placement |
| extended | {counts['extended']} | Six settings × 96 new piles × up to five commands, 12.5 microseconds |

The first 48 piles use seeds 97501–97504, and the 144 comparison piles use 97505–97516. Their reference behavior had been studied previously. The placement and friction tests reuse comparison piles, so treat them as exploratory. The five-command set uses 120601–120608 and was generated separately. Its first two commands can be compared directly with its full sequence in the cleared2 column. Only these 96 configurations were newly generated for this study. Replays, probes, and plate checks are excluded from the 9,024 starts.

The [initial comparison data](input/fresh_261230_1114.json) and [five-command data](input/extended_261230_1443.json) contain positions and orientations. The [benchmark export](input/benchmark_261230_1110.json) supplies the collision pieces. The G140-L04 short exit has a 27.5° approach and 9 mm of shallower exit near 12.4°. The fixed shaft drum starts at −65°. Nominal torque limit is 0.012 N m. The shaker uses 18 Hz and 1.9 times gravity. Both H22 and H24 inserts were used according to capsule size. No axial movement, active gate, or motor retuning was added. The [prior assembly](geometry/channel_g140_l04_261230_0210.step) is a geometry reference and has no pad recess. The pile library spans 21.22–23.52 mm long and 7.44–8.56 mm in diameter. The [supplement profiles](source/reference_261230_1113/refs/supplements_261229_2331.csv), [Japanese product data](source/reference_261230_1113/refs/japan_261229_2331.csv), and size00 engineering proxy supplied the nominal dimensions.

## Contact laws

| Short name | Normal speed ratio e | Sliding coefficient | Stiffness N/m | Rolling coefficient |
|---|---:|---:|---:|---:|
| Hard reference | 0.65 | 0.30 | 8,000 | 0.008 |
| Damping only | 0.40 | 0.30 | 8,000 | 0.008 |
| Smooth damped face | 0.40 | 0.25 | 4,000 | 0.008 |
| Grippy flexible surface, elastic in files | 0.55 | 0.60 | 4,000 | 0.016 |
| Mild damping | 0.55 | 0.30 | 4,000 | 0.008 |
| Grippy at fixed stiffness, grip in files | 0.40 | 0.60 | 8,000 | 0.008 |
| Stiffer damping face, low23 | 0.40 | 0.23 | 8,000 | 0.008 |
| Grippy rim on smooth path, rim only law | 0.40 | 0.60 | 4,000 | 0.016 |

[Material evidence and links](evidence/materials_261230_1442.md) distinguish measured steel friction and plunger rebound from assumptions here. See also [capsule data](evidence/capsule_sources_261230_1115.md) and [published analogues](evidence/analogs_261230_1114.md). Softness alone does not determine damping. A skin may bridge a compliant backing and change its response. The most relevant measurements are those on the assembled, supported face.

The zones column lists individual digits in the diagram. A blank mask leaves everything at the hard reference, regardless of unused pad parameters. The second mask overrides selected digits of the first in hybrid cases. For example, bare_8 uses the last law on zone 8 and the smooth face on zones 1–7. Capsule pairs and fixed pieces outside zones 1–8 always retain the reference law. All case parameters are in the raw results. Zone 0 collects other hardware. Each Ns column sums normal impulse in N s. Each mJ column sums positive compression work in millijoules, which can include recoverable energy. The first command includes the settling interval in those accumulators.

The C++17 solver integrates rigid spherocylinders. Normal forces use a non-tensile linear spring and viscous damper calibrated to a single normal impact. Tangential springs with contact history use 2/7 of normal stiffness and a Coulomb cap. Rolling torque scales with normal load, effective radius, and the rolling coefficient. Gravity-packed initial positions from MuJoCo start with zero velocities. The radius increases by 0.15 mm over 15 ms to limit packing artifacts, and 0.48 s of initial motion precedes the first command. The largest recorded within-command overlap was {numbers['overlap']:.3f} mm. It is a numerical contact penetration. Deformation of printed layers, internal fill motion, shell seams, friction anisotropy, adhesion, aging, manufacturing error, and damage are outside this model.

## How to read the tables

- [Individual sequences](analysis/runs_{suffix}.csv) preserve the starting signature and every outcome. The results folder contains one row per attempted command. A clean turn completes with one exit and no warning. The passed column requires every requested turn to be clean. The stricter ordered column also requires the first waiting capsule, the fully seated capsule, and the detected exit to be the same object.
- A motor stall means less than 2° of progress over 200 ms while at least 90% of the torque limit is commanded for at least 90% of that window. Timeout means a move exceeded its speed-based allowance. Stop includes either. A warning requires at least 0.5 N on both sides separated by more than 120° for 10 ms, with the drum involved. Grouped normals can cancel. This is a trapping proxy without a known damage threshold.
- A center must cross the outlet at −29 mm and reach −32 mm for a counted exit. The checks reject pending detections. Dry counts sequences with any completed empty turn. Miss counts empty turns. Repeat_empty counts sequences with two consecutive completed empty turns. Before_lip counts empty turns where no still-present center had reached the intake plane by the closure check. A nose may protrude earlier. This does not establish a permanent bridge. An early stop reduces exposure to missed feeds.
- In contrasts, up and down count matched sequences switching from 0 to 1 and from 1 to 0 for the given metric. Negative is favorable for stalls. The pp column gives the percentage point change from reference. Intervals use 20,000 resamples of whole seed blocks, with all 12 profiles kept together. They describe variation with starting arrangement, conditional on these profiles and this solver. They omit selection across many arms, model error, and material uncertainty. No experiment here estimates a field failure probability.

## Numerical checks

- The unchanged reference matched {n} archived turn records across controls and main runs, covering {nunique} distinct archived records. All shared fields except the case label were compared. [Contact assignment audit](validation/zone_audit_261230_1446.md) covers 4,120 one-step probes.
- [Impact traces]({resultstamp}) contain the peak positive distance of the nearest capsule point from the plane tangent to the first active rotor contact, expressed in the rotating frame over 2, 4, and 8 ms. The first contact by 1.30 s is used. Blank readings are no hit within this window. The same particle, time, zone, initial gap, and normal speed are verified across arms. This measure can include spin and contacts elsewhere. It is neither a free drop nor an instantaneous restitution coefficient. [Impact summary](analysis/impacts_{suffix}.csv).
- [Plate tests]({latest('validation/coupon_*.csv')}) used a 0.4 m/s isolated normal strike on a flat plate with gravity off for 12 ms. Angles are measured from horizontal. Sliding and rolling checks use gravity. The target restitution is a single-point value, so off-axis and multiple simultaneous contacts can change observed rebound.

## Reproduction

Use Python 3.11.15 with NumPy 1.26.4, SciPy 1.17.1, and a C++17 compiler named c++. The report used ReportLab 5.1.3 and Arial on macOS. For an editable paired trial from the study root, run the commands below. The driver writes into custom. Keep Python assertions enabled. Different compilers or floating-point behavior can change trajectories.

```sh
python source/model_261230_1440.py
python source/trial_261230_1450.py --zones 678 --rebound 0.40 --slide 0.25 --rolling 0.008 --stiffness 4000 --us 12.5 --cycles 2
python validation/replay_261230_1454.py
python source/analysis_261230_1449.py
python source/report_261230_1451.py
```

The analysis expects exactly one file per batch and one bounce file. To regenerate all trajectories, use a separate copy containing source, input, geometry, and the validation script. Make empty results and analysis folders. Run model, screen, combinations, compare, placement, sensitivity, facing, extend, impact, coupon, and analysis, in that order using the timestamped Python files under source. Run the zone audit as described in its note. Each batch writes a fresh CSV and refuses a same-minute filename collision. The report describes these particular runs. Archived positions are sufficient. Optional regeneration of the new 96 piles uses pack_261230_1443.py in a separate Python 3.12.8 environment with MuJoCo 4.2.0 and NumPy 2.6.0. That step writes a new file, which must be explicitly selected in the extend script to replace its frozen input in a new study.
"""
    with readme.open('x') as f:f.write(body)
    paths=[readme,ROOT/report]
    for folder in ('analysis','evidence','geometry','input','results','source','validation'):
        for f in (ROOT/folder).rglob('*'):
            if not f.is_file() or f.name.startswith('.') or '__pycache__' in f.parts:continue
            if folder=='geometry' and (f.stem=='contact_zones_261230_1442' or f.stem=='draw_zones_261230_1441'):continue
            if folder=='validation' and f.name.startswith('impact_'):continue
            if folder=='analysis' and not f.stem.endswith(suffix):continue
            paths.append(f)
    data=ROOT/f'materials_{moment}.zip'
    with zipfile.ZipFile(data,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(paths):z.write(f,Path(ROOT.name)/f.relative_to(ROOT))
    with zipfile.ZipFile(data) as z:assert z.testzip() is None
    print(len(paths),'files',data,data.stat().st_size,sha256(data.read_bytes()).hexdigest())
if __name__=='__main__':package()

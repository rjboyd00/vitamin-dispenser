"""Bundle only verified outputs, with a small separate bench kit."""
from analyze_261230_1544 import *
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

def save(path,files,folder):
    with ZipFile(path,'x',compression=ZIP_DEFLATED,compresslevel=5) as z:
        for f in sorted(files):
            z.write(f,Path(folder)/f.relative_to(ROOT))
    with ZipFile(path) as z:assert z.testzip() is None
    print(path,len(files),path.stat().st_size)
def main():
    suffix=stamp()
    report=sorted(ROOT.glob('feeding_results_*.pdf'))[-1]
    run=sorted((ROOT/'analysis').glob('bottle_2*.csv'))[-1]
    data=run.stem[7:]
    with run.open() as f:b=list(csv.DictReader(f))
    assert len(b)==4968 and len({r['signature'] for r in b})==168
    n=sum(int(r['turns']) for r in b)
    assert sum(int(r['multi']) for r in b)==0
    guide=ROOT/f'guide_{suffix}.md'
    guide.write_text(f"""# Bottle-fed capsule dispenser • Chute, V groove, and moving fingers

Start with the [seven-page report]({report.name}), [single-capsule lift](replay/orbital_lift_261230_1542.mp4), [same-pile comparison](replay/uphill_261230_1537.mp4), or [first physical test](bench/stepped_check_261230_1556.md). All results here are numerical. The printable pieces are static test coupons. No printer, actuator, commercial bottle, capsule surface, or dispensing reliability was tested physically.

## Reading the results

- [V mouth and slot dimensions](validation/vee_geometry_261230_1545.md) and [print guide](bench/channel_comparison_261230_1546.pdf). The V is defined by the flanks and their upper rim. The through gap between the two halves is a different dimension. A flush rim continues into flat lands. A raised rim adds 2.4 mm high walls. The straight strips reproduce the aligned section with a recessed slot floor. The two stepped pairs reproduce the actual contact solids with an open slot in the neutral position. None includes drive hardware.
- [Width comparison](analysis/width_test_{data}.csv) and [split by capsule class](analysis/width_sizes_{data}.csv). These match the same 72 stored starts, including the 24 initial V runs. Do not add the first 24 twice. [Paired switches](analysis/paired_{data}.csv) count losses and gains and give changes in percentage points. A 95% interval resamples the six matched seed groups 20,000 times. It omits selection across many configurations, material error, printing variation, and model uncertainty.
- [All sequence counts](analysis/performance_{data}.csv), [individual runs](analysis/bottle_{data}.csv), [by size](analysis/by_size_{data}.csv), [isolated tests](analysis/isolated_{data}.csv), [individual size classes](analysis/diameters_{data}.csv), [numerical sensitivity](analysis/numerics_{data}.csv), and [geometry settings](analysis/parameters_{data}.csv). Each folder of raw results contains CSV tables. Dimensions are in millimeters, times in seconds unless labeled, mass in grams, forces in newtons, and rotation in degrees for measured capsule angles.
- [Controls for the +1.50 mm mouth](analysis/controls_{data}.csv), [command-level inlet diagnostics](analysis/transfer_{data}.csv), and [example lead poses](validation/inlet_poses_261230_1553.csv). In the latter, wall identifies the individual solid with the most integrated backward normal resistance during the dwell. In this example, 95 is the right throat wall. The lead is the furthest downstream nose, which can belong to a different capsule than the seated and released one. At the second closure the same lead ID was found in the moving and locked example, and only the locked one was seated. Run validation/inlet_261230_1553.py for the instrumented replay. Compare the [physical test sequence](bench/test_sequence_261230_1548.md) before interpreting the trends.
- [Miss locations](analysis/misses_{data}.csv), [breakdown](analysis/sites_{data}.csv), [contact partners and force balance](validation/contacts_261230_1533.md), [where a moving finger pinches](replay/clearance_261230_1541.png), and [movie evidence](replay/notes_261230_1542.md). Coordinates are relative to shaft center. Feed moves toward positive Y and height increases along Z.
- [Motion checks](validation/movement_261230_1536.md) and [matched isolated replays](validation/raised_replays_261230_1540.md). Early moving-cover and tapping-bank trials had rigid interference. They are exploratory failures, excluded from the V panel. Geometry checks indicate separation of the modeled moving parts of the V designs. These checks cannot establish practical clearances or safety.

## Design and sampling

There are {len(b):,} loaded simulation starts with {n:,} commands, including 886 replays of two archived surfaces. These reuse 168 modeled starting piles. The separate 5,028 single-capsule trials include exploratory searches, shared poses, and controls. No multi-exit turn appeared in the loaded batches. That observation is restricted to the long capsule profiles and modeled clearances. It says nothing about shorter capsules, coated caplets, tablets, softgels, shell damage, or unsupervised use.

The reference and variants use 12 profiles between 21.22 and 23.52 mm long. H22 and H24 denote the two drum inserts. The shaker acts in the feed and vertical directions at 18 Hz, up to 1.9 times gravity during its active window. The nominal rotor limit is 0.012 N m. The holding interval is 0.56 seconds. The contact law for the eight selected chute and drum areas uses a target normal speed ratio of 0.40, sliding coefficient 0.23, effective stiffness 8,000 N/m, and rolling coefficient 0.008. The alternative surface uses 0.40, 0.25, 4,000, and 0.008. These are assumptions from the preceding material study. The bottle, other hardware, and pair contacts retain 0.65, 0.30, 8,000, and 0.008. No specific filament was calibrated.

The three-command screen, second, spacing, and bulk batches used subsets of previous piles at 25 microseconds. The 24 piles in vbulk match the ones in bulk. The quiet arms remove the shaker. The five-command confirm batch used 72 other starts at 12.5 microseconds, generated by gravity packing in MuJoCo, with 15 or 16 capsules. The first 24 were reused by unique, face, refine, and vcheck. The remaining 48 were used by widths after the first V comparison. The fixed batch locks the +1.5 mm flush design for all 72. The quiet and finer batches repeat this pair of geometries across all 72 with no global shaker or a smaller time step, respectively. Earlier use of these piles in other geometries and exploration of multiple widths limit inference. No rare-event or physical success probability follows from these counts.

A clean command finishes with one exit and no sustained squeeze on the drum or feeder. Warnings require at least 0.5 N on two opposing contact groups, more than 120° apart, for 10 ms involving that moving part. Startup feeder warnings also fail the sequence. Contacts can cancel within groups. A motor stall requires less than 2° of progress over 200 ms near torque limit. A timeout also stops the sequence. Miss is an empty completion. Repeat is a sequence with two consecutive empty completions. Stops limit the opportunity for misses. Over025 counts cases with more than 0.25 mm of numerical contact overlap, including settling. Pass025 additionally excludes those cases. This is a sensitivity filter only. Large penetrations, notably with the fast driven fingers under load, undermine physical interpretation. The actuator follows a prescribed path even when a real one might stall or deflect.

At closure the leading capsule has the foremost point along Y. A partial miss takes priority over other locations. The other bins use that capsule’s center. Contact and resist columns are impulses during the loading dwell in mN·s. Resist uses only the backward part of the normal force. The largest contributor indicates a candidate obstruction. Forces are not measured. Contact examples use separate detailed probes. Exclude interrupted turns from dwell analysis. The 314 missed turns include repeated failures on the same piles under two contact assumptions. Never treat 314 misses as 314 independent jams.

The isolated trials drop one capsule, let it settle for 0.50 s, ramp motion over 0.10 s, and observe for 3.0 s from activation with the drum open and no shaker. Toe marks center crossing 12 mm before the lip. Lip marks first nose contact with the inlet plane. A 10° plan-view cutoff is an engineering comparison, independent of pitch and physical damage. The isolated 60 and 48 pose groups differ in poses and step size. Lift and mirror are the four-pose parameter scouts. The movies show selected cases, including a 70° initial blank that is partly aligned by settling alone. The active pile video uses a different slower geometry. Its two releases cannot be attributed to continuous lifting. See the impulse audit.

## Reproduce

Keep assertions enabled. Python 3.11, NumPy 1.26.4, SciPy 1.17.1, and a C++17 compiler under the name c++ were used for the core. ReportLab 5.1.3 and Arial were used for the PDF. CadQuery 2.8 and Trimesh are used to generate and check the separate rail meshes with bench/teeth_261230_1555.py. The stored pack files allow replay without regenerating the inputs. For a fresh audit in a clean extraction, run the following from the project folder.

```sh
python validation/reproduce_261230_1548.py
python source/analyze_261230_1544.py
python source/report_261230_1546.py
```

To regenerate raw data use a separate copy with an empty results folder. Build with feed_261230_1530.py, which also runs the archived checks. Then run the dated Python files in source for screen, second, spacing, confirm, bulk, refine, face, solo, lift, mirror, trough, vee, loaded_v, five_v, widths, and controls, followed by analyze and report. Reference and alternate compilers can change a contact trajectory. The V profile panel uses cases starting with vfast and vslow. For other widths change the margin parameter in a new case. Set the gap field to a negative value to specify absolute slot width in mm. Positive gaps are fractions of the nominal insert diameter. The channel file defines the motion and geometry. The output driver protects same-minute filenames. Use one raw file per batch when analyzing. Results in validation and replay contain separate diagnostics and are excluded from the experiment counts.
""")
    skip={'stepped_view_261230_1557.pdf','probe_261230_1530.py','bounds_261230_1535.csv','intersections_261230_1535.csv'}
    files=[report,guide]
    for folder in ('input','source','analysis','results','validation','bench','replay'):
        for f in (ROOT/folder).rglob('*'):
            if not f.is_file() or '__pycache__' in f.parts or 'drafts' in f.parts or f.name.startswith('.') or f.name in skip:continue
            if f.name.startswith(('one_capsule_','vee_profile_','vee_review','review_')):continue
            if folder=='analysis' and not f.stem.endswith(data):continue
            files.append(f)
    save(ROOT/f'fit_pieces_{suffix}.zip',[f for f in files if f.parent.name=='bench' and f.suffix in ('.stl','.step','.csv','.md','.pdf')],f'fit_pieces_{suffix}')
    save(ROOT/f'feed_study_{suffix}.zip',files,ROOT.name)
if __name__=='__main__':main()

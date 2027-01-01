"""Check the saved assignments against the catalog using a clean build in temporary storage."""
from pathlib import Path
import os, sys, tempfile, subprocess, shutil

HERE=Path(__file__).resolve().parent

def verify(table):
    def python(path,*args):
        subprocess.run([sys.executable,'-B',str(path),*map(str,args)],check=True)
    lower=HERE/'lower'
    bounds=lower/'bounds_261231_1727'
    python(lower/'check_261231_1729.py',bounds/'fixed_bound_24_261231_1729.json')
    python(lower/'direct_261231_1730.py')
    python(lower/'forcecheck_261231_1727.py',bounds/'fixed_bound_23_261231_1727.json')
    python(lower/'paircheck_261231_1725.py',bounds/'axis_pairs_13_261231_1725.json')
    python(HERE/'depth/seven_261231_1714.py')
    with tempfile.TemporaryDirectory() as staging:
        work=Path(staging)/'inserts'
        work.mkdir()
        (work.parent/'library').symlink_to(HERE.parent/'library',target_is_directory=True)
        for dependency in ('verify_table_261231_1726.py','polish_261231_1659.py',
                            'inspect_261231_1654.py','columns_261231_1658.py',
                            'evaluate_261231_1657.py','cores_261231_1657.npy'):
            shutil.copyfile(HERE/dependency,work/dependency)
        for module in ('rotations_261231_1656','surface_261231_1658'):
            flags=['-dynamiclib'] if sys.platform=='darwin' else ['-shared','-fPIC']
            subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3',*flags,str(HERE/(module+'.cpp')),
                            '-o',str(work/(module+'.dylib'))],check=True)
        python(work/'verify_table_261231_1726.py',table)
if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else sorted(HERE.glob('pocket_assignments_*.csv.gz'))[-1])

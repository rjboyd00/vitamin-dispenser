"""Build and validate the expanded catalog. Run with Python 3, NumPy, and SciPy."""
from datetime import datetime
from apertures_261231_1613 import Catalog,export
from check_261231_1616 import main as validate

if __name__=="__main__":
    stamp=datetime.now().strftime('%y%m%d_%H%M')
    print('Writing',stamp,flush=True)
    export(Catalog(extended=True),stamp)
    validate(True,stamp)

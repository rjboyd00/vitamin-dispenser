"""Keep partial results separate from automatically generated, matched reports."""
import ctypes,sys,subprocess
from campaign_261231_1625 import main,HERE
if __name__=='__mp_main__':
    err=ctypes.CDLL(None).pthread_set_qos_class_self_np(0x11,0)
    if err:print('Utility scheduling unavailable',err,flush=True)
if __name__=='__main__':
    main()
    if not list(HERE.glob('flow_analysis_*/guide_*.md')):
        subprocess.run([sys.executable,'-B','-u',str(HERE/'flow_statistics_261231_1631.py'),'--run'],check=True)

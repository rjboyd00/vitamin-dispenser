"""Run the frozen driver with macOS utility-level worker threads."""
import ctypes
from campaign_261231_1625 import main
if __name__=='__mp_main__':
    # This is for sustained computation. UI work retains priority.
    err=ctypes.CDLL(None).pthread_set_qos_class_self_np(0x11,0)
    if err:print('Utility scheduling unavailable',err,flush=True)
if __name__=='__main__':main()

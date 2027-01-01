"""Pitch the complete frame about X by turning gravity in the local frame. The saved pile is released at this pitch."""
import feed_261230_1530 as engine
from combine_261231_0020 import *
TILTS={}
def tilt(name,angle):
    alias=f't{angle}_{name}'
    TILTS[alias]=angle
    return variant(alias,name,REG[name])
PITCH=[tilt(name,d) for name in ('old_stock','old_rise','quick_stock','quick_low','quick_guide','six_keys','ten_arc','middle_neat') for d in (7,11)]
exe=ROOT/'build/mount_261231_0021'
@lru_cache(None)
def tilted_walls(name,drum):
    geoms,groups=walls(name,drum)
    return geoms,groups+text([TILTS.get(name,0)])
def use_mount(compile=False):
    if compile:
        exe.parent.mkdir(exist_ok=True)
        subprocess.run(['c++','-std=c++17','-O3','-Wall','-Wextra',str(ROOT/'source/mount_261231_0021.cpp'),'-o',str(exe)],check=True)
    engine.BIN=exe
    engine.walls=tilted_walls
if __name__=='__main__':
    use_mount(True)
    batch('angle',jobs(PITCH,TEST[24:36],law=OFF,us=25,n=3),workers=10)

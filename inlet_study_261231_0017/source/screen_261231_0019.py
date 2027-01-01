from motion_261231_0018 import *
from transition_261231_0018 import Entry,variant,REG
FAST='full_12_24'
OPTIONS=dict(stock=Entry(),rise=Entry(boost=2.5),high=Entry(boost=4),soft=Entry(bank=.65,flat=2.8),
  wide=Entry(flat=3.9),vee=Entry(bank=1.,flat=1.4),slope=Entry(drop=4.5,boost=2.52),
  chute=Entry(drop=5.8,boost=4.6,bank=.8,flat=2.4),
  lead=Entry(bevel=2),corner=Entry(bevel=3.5,run=9),flare=Entry(flare=26),
  bell=Entry(bevel=2.5,flare=28),guide=Entry(guide=10),
  funnel=Entry(bevel=1.2,guide=9,flat=2.6),low=Entry(hood=7),
  loft=Entry(boost=2.2,drop=3.15,bank=.8,bevel=2,flare=30),
  blend=Entry(boost=3,drop=4.25,bank=.85,flat=2.5,bevel=1.6,guide=10),
  softlip=Entry(boost=1.7,bank=.7,flat=2.4,bevel=2,flare=29,hood=5))
DRIVES={'old':BASELINE,'quick':FAST}
SCREENS={t:[variant(t+'_'+k,b,v) for k,v in OPTIONS.items()] for t,b in DRIVES.items()}
if __name__=='__main__':
    batch('entry',jobs(SCREENS['quick']+SCREENS['old'],TEST[12:24],law=OFF,us=25,n=3)
          +jobs(SCREENS['old'],TEST[12:24],law=SHAKE,us=25,n=3),workers=14)

"""Recompute the staged parts budget from the archived US listing snapshot."""
from decimal import Decimal
from pathlib import Path
from csv import DictWriter,DictReader
OUT=Path(__file__).resolve().parent
DIGI='https://www.digikey.com/en/products/detail/'
ADA='https://www.adafruit.com/product/'
POL='https://www.pololu.com/product/'
SF='https://www.sparkfun.com/'
PARTS=[]
def add(group,q,part,usd,source,evidence,purpose):
    cost=Decimal(usd)
    PARTS.append(dict(stage=group,qty=q,part=part,unit_usd=cost,subtotal_usd=cost*q,
                      use=purpose,us_listing=source,evidence=evidence,checked='2027-01-01'))
def digi(group,q,part,usd,url,stock,purpose):
    add(group,q,part,usd,DIGI+url,'DigiKey indexed snapshot '+stock+' old, stock shown. Recheck before ordering.',purpose)
add('bench',1,'Pico H RP2040 SC0917','5.00','https://www.pishop.us/product/raspberry-pi-pico-h-pre-soldered-headers/','PiShop US in stock','Preinstalled pins, USB logging')
digi('bench',1,'SparkFun SEN-14727 TAL221 100 g','14.50','sparkfun-electronics/14727/9555601','3 months','Weigh cup experiment. SparkFun direct showed backorder.')
add('bench',1,'SparkFun SEN-13879 HX711','4.95',SF+'sparkfun-load-cell-amplifier-hx711.html','SparkFun in stock','Separate analog and logic supplies')
digi('bench',2,'Vishay TSAL6200','0.50','vishay-semiconductor-opto-division/TSAL6200/1681339','3 months','940 nm infrared source, 5 mm body')
digi('bench',2,'Vishay TEFT4300','0.70','vishay-semiconductor-opto-division/TEFT4300/1681175','3 months','Phototransistor, 3 mm body')
digi('bench',2,'onsemi 2N3904BU','0.29','onsemi/2N3904BU/1413','3 months','Emitter low-side NPN switch')
for pn,order,age,purpose in [
    ('180R','1741307','5 months','180 ohm LED series'),
    ('2K20','1830358','1 month','2.2 kilohm transistor base series'),
    ('10K0','CF14JT10K0CT-ND/1830374','4 months','10 kilohm receiver pull-up'),
    ('100K','1741263','3 months','100 kilohm base to emitter pull-down')]:
    digi('bench',2,'Stackpole CF14JT'+pn,'0.10','stackpole-electronics-inc/CF14JT'+pn+'/'+order,age,purpose+' 0.25 W')
add('supplies',1,'PRT-00116','1.95',SF+'break-away-headers-straight.html','SparkFun in stock','0.1 inch header strip for HX711')
for pn,price,use in [('239','5.95','830-point breadboard'),('758','3.95','40 male-to-male jumpers 150 mm'),('592','2.95','USB-A to Micro-B data cable if host has USB-A')]:
    add('supplies',1,'Adafruit '+pn,price,ADA+pn,'Adafruit in stock',use)
for group,pn,price,use in [('future common','5155','29.95','Stair motor with incremental encoder'),
        ('future common','4763','3.00','30 cm encoder and motor cable'),
        ('future common','2130','10.95','Dual brushed motor driver, 1.2 A continuous per channel'),
        ('future drum','992','23.95','100 to 1 drum motor')]:
    add(group,1,'Pololu '+pn,price,POL+pn,'Listed on US Pololu bulk order form with stock, confirm at checkout',use)
add('future common',1,'Adafruit 169 SG92R','5.95',ADA+'169','Adafruit in stock','Candidate sprung holdback drive, test with separate power')
digi('future power',1,'Mean Well GST25U05-P1J','14.30','mean-well-usa-inc/GST25U05-P1J/7703672','3 months','Regulated 5 V 4 A candidate for actuator rail')
digi('future power',1,'Same Sky PJ-010AH','0.95','same-sky-formerly-cui-devices/PJ-010AH/1644503','3 months','Candidate matching power jack for dedicated power board')
digi('future drum',1,'Adafruit 6357 AS5600','5.95','adafruit-industries-llc/6357/26832926','3 months','Output angle sensor. Adafruit direct out of stock.')
add('future floor',1,'Adafruit 169 SG92R','5.95',ADA+'169','Adafruit in stock','One example actuator for an isolated slide coupon, pending measured stroke and force')
if __name__=='__main__':
    path=OUT/'order_270101_1624.csv'
    if not path.exists():
        with path.open('x',newline='')as f:
            writer=DictWriter(f,fieldnames=list(PARTS[0]))
            writer.writeheader();writer.writerows(PARTS)
    with path.open()as f:rows=list(DictReader(f))
    assert rows==[{k:str(v) for k,v in r.items()}for r in PARTS]
    sums={stage:sum(x['subtotal_usd']for x in PARTS if x['stage']==stage)for stage in dict.fromkeys(r['stage']for r in PARTS)}
    assert sums['bench']==Decimal('28.23') and sums['supplies']==Decimal('14.80')
    print(sums)

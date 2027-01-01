"""Japanese market label dimensions, transcribed from the cited product tables."""
import csv
from pathlib import Path
from datetime import datetime
from collections import Counter
from decimal import Decimal

# Label, shape proxy, major mm, minor mm, thickness mm, whole mass mg.
# Zero minor = published diameter. Zero thickness = circular capsule assumption.
DATA = {
'00061993-003':[
('Januvia 12.5', 'round',6.1,0,2.7,104),
('Januvia 25','caplet',9.1,3.8,2.5,105),
('Januvia 50','caplet',11.5,4.8,3.1,209),
('Januvia 100','round',9.8,0,4.2,416)],
'00050468':[
('Diovan 20','round',7.1,0,2.6,100),
('Diovan 40','round',7.1,0,2.8,100),
('Diovan 80','round',8.6,0,3.7,210),
('Diovan 160','caplet',14.6,5.8,5.7,410)],
'00070625-004':[
('Tarlige 2.5','round',6.7,0,3.4,105),
('Tarlige 5','caplet',10.8,5.7,3.8,208),
('Tarlige 10','caplet',12.2,6.5,4.4,311),
('Tarlige OD 2.5','round',6.6,0,2.8,90),
('Tarlige OD 10','round',8.1,0,4.1,200)],
'00051110-002':[
('Seibule 25','caplet',10,4.5,2.9,129),
('Seibule 75','caplet',12,5,3.3,184)],
'00068294-002':[
('Evrenzo 20','round',5.6,0,3,90),
('Evrenzo 50','round',8.1,0,3.7,210),
('Evrenzo 100','caplet',13.1,7,5,420)],
'00071257-004':[
('Silodosin JG 2','round',6.6,0,3.1,107),
('Silodosin JG 4','caplet',11.2,6.2,3.9,212),
('Silodosin JG OD 2','round',6.5,0,3,100),
('Silodosin JG OD 4','round',8,0,3.8,200)],
'00065981-001':[
('Urief 2','round',6.4,0,3.2,104),
('Urief 4','caplet',11,6,3.7,208),
('Urief OD 2','round',6.4,0,3,100)],
'00071041-002':[
('Tenapanor KH701 5','round',5.1,0,2.6,51.5),
('Tenapanor KH702 10','caplet',8.3,4.8,3.4,103),
('Tenapanor KH703 20','caplet',10.4,6,4.3,206),
('Tenapanor KH704 30','caplet',11.9,6.9,4.9,309)],
'00062726':[
('Forxiga 5','round',7.1,0,3.2,130),
('Forxiga 10','diamond',10.9,7.9,4,260)],
'00052867':[('Zetia EZ10 10','caplet',8.1,4.1,2.4,100)],
'00059342-002':[('Prazaxa 75','capsule',18,6,0,280),('Prazaxa 110','capsule',19,7,0,390)],
'00067138-002':[('Tasigna 50','capsule',14.5,5.3,0,140),('Tasigna 150','capsule',19.4,6.7,0,380)],
'00068179-002':[('Diltiazem Towa 100','capsule',17.7,6.3,0,309),('Diltiazem Towa 200','capsule',21.8,7.6,0,594)],
'00055658-001':[('Nifedipine Sawai 5','softgel',9.5,6.3,0,250),('Nifedipine Sawai 10','softgel',18.4,6.9,0,660)],
'00065143-001':[('Jardiance 10','round',9.1,0,3.65,257),('Jardiance 25','caplet',11.1,5.6,3.8,206)],
'00065352-001':[('Metformin Nipro 250','round',9.2,0,4.3,281.5),('Metformin Nipro 500','caplet',16.1,7.7,5.3,561)],
'00069005-002':[('Metformin Meiji 250','round',9.2,0,4.2,286.95),('Metformin Meiji 500','caplet',15.9,7.4,5.6,567.3)],
'00062238-001':[('Valaciclovir YD 500','caplet',18.7,7.4,6.3,696.5)],
'00067182-001':[('Valaciclovir NPI 500','caplet',18.5,7.5,6.2,700)],
'00062189-001':[('Valaciclovir Towa 500','caplet',17.6,8.2,6,728)],
'00065349-001':[('Metformin JG 250','round',9.1,0,4.3,272),('Metformin JG 500','caplet',15.6,7.1,5.7,541)],
'00065306-001':[('Metformin Sanwa 500','caplet',13.7,8.7,6.1,565)]
}
def build():
    records=[]
    seen=set()
    for code,table in DATA.items():
        url='https://www.kegg.jp/medicus-bin/japic_med_product?id='+code
        for label,shape,L,W,H,mg in table:
            basis='diameter and thickness' if not W else 'length and diameter; round section assumed' if not H else 'three axes'
            W=W or L
            H=H or W
            key=shape,L,W,H
            assert key not in seen and L>=W>=H>0 and mg>0,key
            seen.add(key)
            records.append([f'jp{len(records)+1:02}',label+' mg',shape,L,W,H,Decimal(str(mg))/1000,url,basis])
    return records
if __name__=='__main__':
    rows=build()
    path=Path(__file__).with_name(datetime.now().strftime('japan_%y%m%d_%H%M.csv'))
    with path.open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow('id label shape length_mm width_mm thickness_mm mass_g source basis'.split())
        w.writerows(rows)
    print(path,len(DATA),len(rows),Counter(r[2] for r in rows))

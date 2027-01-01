"""Prelabel only the fixtures. Leave every physical observation blank."""
import csv
from pathlib import Path
from datetime import datetime
from itertools import product
folder=Path(__file__).resolve().parents[1]/'bench'
stamp=datetime.now().strftime('%y%m%d_%H%M')
def sheet(name,columns,rows):
    with (folder/f'{name}_{stamp}.csv').open('x',newline='') as out:
        w=csv.writer(out);w.writerow(columns)
        for row in rows:w.writerow(row+['']*(len(columns)-len(row)))
if __name__=='__main__':
    sheet('fit_log',('cassette nominal_d_mm mouth_type total_extra_mm nominal_mouth_mm direction trial_id print_id surface '
        'blank_id max_d_mm length_mm mass_g measured_mouth_A_mm measured_mouth_B_mm measured_slot_mm start_yaw_deg '
        'seats_without_force breakaway_tilt_deg motion_type clears_channel exit_yaw_deg observations video').split(),
        [[s,diam,name,extra,round(diam+extra,2),way] for (s,diam),name,extra,way in product(
          [('H22',7.60),('H24',8.56)],['flush rim','2.4 mm shoulder'],[.3,.8,1.5],['A-B','B-A'])])
    sheet('feed_log',('trial_id setup_id print_id surface batch_id nominal_design actual_gap_mm actual_mouth_mm shoulder_mm '
        'blank_d_mm blank_length_mm blank_mass_g bottle_count drive_hz radius_mm phase_deg shake_hz shake_peak_g '
        'command lead_id center_to_lip_mm nose_past_lip_mm yaw_at_toe_deg yaw_at_lip_deg seated outlet_count '
        'motor_stop trapping_position damage recovery notes video').split(),[[] for _ in range(5)])

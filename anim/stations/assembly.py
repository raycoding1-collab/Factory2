"""Stage 4 Hero Assembly Station Trajectories:
  - SCARA mainboard pick -> vision dwell (90 ms) -> 2 mm precision drop -> release
  - 6-axis BTB connector buckling -> vision dwell -> 2 mm slow approach -> <=10 N compliance press
  - Electric torque screwdriver -> M1.3 spin & torque-off
  - Adhesive dispenser perimeter bead & back-glass vacuum press
"""
from __future__ import annotations

import math
import numpy as np
from spec.loader import load_spec
from anim.profiles import MultiAxisTrajectory, plan_scurve
from anim.ik_scara import ScaraParams, ik_scara, fk_scara
from anim.ik_6axis import SixAxisParams, ik_6axis, fk_6axis, tool_down_rotation


def build_scara_mainboard_trajectory() -> dict:
    """Build complete C2-smooth SCARA mainboard pick-and-place trajectory in robot base frame.

    Robot base sits at (x_cell, +0.26, table_z=0.86) facing -Y (rot_z = -90 deg).
    In robot local frame:
      - Pick feeder nest: (0.14, +0.16, z_pick)
      - Place into phone midframe on pallet: (0.26, 0.00, z_place)
    """
    spec = load_spec()
    sp = ScaraParams.from_spec()
    pm = spec["precision_motion"]
    dwell_vis = float(pm["vision_dwell_s"])          # 0.090 s
    final_d = float(pm["final_approach_dist_m"])     # 0.002 m
    final_v = float(pm["final_approach_vel_mps"])    # 0.025 m/s
    cup_comp = float(pm["vacuum_cup_compress_m"])    # 0.0008 m

    # Table z = 0.86, conveyor top = 0.90, pallet h = 0.016, phone midframe bay = 0.00225
    # Vacuum gripper tip is 0.068 m below J4 flange -> flange z_contact = (0.90 + 0.016 + 0.00225 - 0.86) + 0.068 = 0.12625 m
    z_place_contact = 0.12625
    z_place_pre = z_place_contact + final_d          # 2 mm above seat
    z_safe = 0.185                                   # clearance height (well within quill_top_z = 0.200)
    z_pick_contact = 0.122
    z_pick_pre = z_pick_contact + final_d

    # Slow final approach limits (same smoothness, precision speed)
    v_slow = (sp.v_max[0] * 0.25, sp.v_max[1] * 0.25, final_v, sp.v_max[3] * 0.25)
    a_slow = (sp.a_max[0] * 0.15, sp.a_max[1] * 0.15, 0.8, sp.a_max[3] * 0.15)
    j_slow = (sp.j_max[0] * 0.10, sp.j_max[1] * 0.10, 40.0, sp.j_max[3] * 0.10)

    # Normal production speed (85% of calibrated max for realistic cleanroom duty cycle)
    v_run = tuple(v * 0.85 for v in sp.v_max)
    a_run = tuple(a * 0.72 for a in sp.a_max)
    j_run = tuple(j * 0.65 for j in sp.j_max)

    q_home = ik_scara(0.18, 0.12, z_safe, 0.0, params=sp)
    q_pick_hi = ik_scara(0.14, 0.16, z_safe, 0.0, params=sp)
    q_pick_pre = ik_scara(0.14, 0.16, z_pick_pre, 0.0, params=sp)
    q_pick_lo = ik_scara(0.14, 0.16, z_pick_contact - cup_comp, 0.0, params=sp)
    q_place_hi = ik_scara(0.26, 0.0, z_safe, 0.0, params=sp)
    q_place_pre = ik_scara(0.26, 0.0, z_place_pre, 0.0, params=sp)
    q_place_lo = ik_scara(0.26, 0.0, z_place_contact - cup_comp, 0.0, params=sp)

    traj = MultiAxisTrajectory(4, q_home)
    traj.add_move(q_pick_hi, v_run, a_run, j_run, label="to_pick_hi")
    traj.add_move(q_pick_pre, v_run, a_run, j_run, label="to_pick_pre")
    traj.add_dwell(dwell_vis * 0.7, label="pick_vision_dwell")
    t_pick_contact = traj.add_move(q_pick_lo, v_slow, a_slow, j_slow, min_duration=0.09, label="pick_final_approach")
    traj.add_dwell(0.06, label="vacuum_grab_hold")
    traj.add_move(q_pick_hi, v_run, a_run, j_run, label="pick_retract")
    traj.add_move(q_place_hi, v_run, a_run, j_run, overlap=0.02, label="carry_to_frame")
    traj.add_move(q_place_pre, v_run, a_run, j_run, label="place_fast_approach")
    traj.add_dwell(dwell_vis, label="place_vision_dwell")
    t_place_contact = traj.add_move(q_place_lo, v_slow, a_slow, j_slow, min_duration=0.11, label="place_final_2mm")
    t_place_release = traj.add_dwell(0.08, label="place_seat_hold")
    traj.add_move(q_place_hi, v_run, a_run, j_run, label="place_retract")
    traj.add_move(q_home, v_run, a_run, j_run, label="return_home")

    return {
        "traj": traj,
        "params": sp,
        "t_pick_contact": t_pick_contact,
        "t_place_contact": t_place_contact,
        "t_place_release": t_place_release,
        "duration": traj.total_duration,
    }


def build_six_axis_btb_trajectory() -> dict:
    """Build compact 6-axis BTB connector buckling trajectory with <=10 N force-compliance pause.

    Robot base sits at (x_cell, +0.38, table_z=0.86) facing -Y (rot_z = -90 deg).
    Tool tip is +0.088 m along flange +X (pointing straight DOWN via tool_down_rotation).
    Phone BTB connector sits at local (0.38, 0.0, z_btb_top = 0.060 m above table).
    Therefore flange Z at contact = 0.060 + 0.088 = 0.148 m.
    """
    spec = load_spec()
    p6 = SixAxisParams.from_spec()
    pm = spec["precision_motion"]
    dwell_vis = float(pm["vision_dwell_s"])          # 0.090 s
    final_d = float(pm["final_approach_dist_m"])     # 0.002 m
    comp_d = float(pm["btb_compliance_m"])           # 0.00045 m elastic snap
    hold_s = float(pm["btb_hold_s"])                 # 0.140 s <=10 N press hold

    R_down = tool_down_rotation(0.0)
    z_contact = 0.1480
    z_press = z_contact - comp_d
    z_pre = z_contact + final_d
    z_safe = 0.245

    v_run = tuple(v * 0.80 for v in p6.v_max)
    a_run = tuple(a * 0.65 for a in p6.a_max)
    j_run = tuple(j * 0.55 for j in p6.j_max)

    v_slow = tuple(v * 0.12 for v in p6.v_max)
    a_slow = tuple(a * 0.08 for a in p6.a_max)
    j_slow = tuple(j * 0.06 for j in p6.j_max)

    q_home = ik_6axis((0.32, -0.14, z_safe), R_down, params=p6)
    q_above = ik_6axis((0.38, 0.057, z_safe), R_down, params=p6, prev_joints_deg=q_home)
    q_pre = ik_6axis((0.38, 0.057, z_pre), R_down, params=p6, prev_joints_deg=q_above)
    q_touch = ik_6axis((0.38, 0.057, z_contact), R_down, params=p6, prev_joints_deg=q_pre)
    q_press = ik_6axis((0.38, 0.057, z_press), R_down, params=p6, prev_joints_deg=q_touch)

    # Second BTB connector 14 mm away along phone width
    q_b2_hi = ik_6axis((0.38, 0.043, z_safe - 0.04), R_down, params=p6, prev_joints_deg=q_press)
    q_b2_pre = ik_6axis((0.38, 0.043, z_pre), R_down, params=p6, prev_joints_deg=q_b2_hi)
    q_b2_press = ik_6axis((0.38, 0.043, z_press), R_down, params=p6, prev_joints_deg=q_b2_pre)

    traj = MultiAxisTrajectory(6, q_home)
    traj.add_move(q_above, v_run, a_run, j_run, label="fast_approach_xy")
    traj.add_move(q_pre, v_run, a_run, j_run, label="fast_descend_to_2mm")
    traj.add_dwell(dwell_vis, label="btb1_vision_dwell")
    t_btb1_contact = traj.add_move(q_touch, v_slow, a_slow, j_slow, min_duration=0.10, label="btb1_slow_2mm")
    t_btb1_buckle = traj.add_move(q_press, v_slow, a_slow, j_slow, min_duration=0.06, label="btb1_force_press_8_5N")
    traj.add_dwell(hold_s, label="btb1_force_hold")
    traj.add_move(q_b2_hi, v_run, a_run, j_run, label="retract_to_btb2")
    traj.add_move(q_b2_pre, v_run, a_run, j_run, label="btb2_approach")
    traj.add_dwell(dwell_vis, label="btb2_vision_dwell")
    t_btb2_buckle = traj.add_move(q_b2_press, v_slow, a_slow, j_slow, min_duration=0.12, label="btb2_force_press")
    traj.add_dwell(hold_s * 0.8, label="btb2_force_hold")
    traj.add_move(q_home, v_run, a_run, j_run, label="return_home")

    return {
        "traj": traj,
        "params": p6,
        "t_btb1_contact": t_btb1_contact,
        "t_btb1_buckle": t_btb1_buckle,
        "t_btb2_buckle": t_btb2_buckle,
        "duration": traj.total_duration,
    }


def eval_perimeter_dispense(u: float, length_m: float = 0.149, width_m: float = 0.070) -> tuple[float, float]:
    """Evaluate smooth rectangular perimeter adhesive dispensing path for u in [0, 1]."""
    u = max(0.0, min(1.0, u))
    hx, hy = 0.5 * length_m, 0.5 * width_m
    perim = 2.0 * (length_m + width_m)
    d = u * perim
    if d < length_m:
        return -hx + d, -hy
    d -= length_m
    if d < width_m:
        return hx, -hy + d
    d -= width_m
    if d < length_m:
        return hx - d, hy
    d -= length_m
    return -hx, hy - d

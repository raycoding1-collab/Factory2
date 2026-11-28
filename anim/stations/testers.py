"""Stage 2, 5, 6, 7 motion generators: 40-slot tester drawers, RF chamber door, AGVs, 6.0 s line exit."""
from __future__ import annotations

import math
from spec.loader import load_spec
from anim.profiles import plan_scurve


def eval_board_drawer_y(t_s: float, stroke_m: float = 0.52) -> float:
    """Return S-curve drawer Y extension (0 = fully closed inside tester, -stroke = open for loading)."""
    prof = plan_scurve(stroke_m, v_max=0.85, a_max=4.5, j_max=45.0)
    # 0.0..1.15s: open (-stroke) while robot loads last mainboard
    # 1.15..2.15s: smooth S-curve slide shut to 0.0
    if t_s < 1.15:
        return -stroke_m
    p, _, _, _ = prof.eval(t_s - 1.15)
    return -stroke_m + p


def eval_rf_door_z(t_s: float, stroke_m: float = 0.34) -> float:
    """Return pneumatic RF anechoic chamber door vertical offset (0 = sealed closed, +stroke = open)."""
    prof = plan_scurve(stroke_m, v_max=0.9, a_max=6.0, j_max=60.0)
    if t_s < 0.30:
        return stroke_m
    p, _, _, _ = prof.eval(t_s - 0.30)
    return stroke_m - p


def eval_agv_x(t_s: float, x_start: float, direction: float = 1.0) -> float:
    """Smooth constant-cruise AGV glide along the 5G logistics aisle (1.2 m/s max)."""
    speed = float(load_spec()["machines"]["agv"]["max_vel_mps"]) * 0.85
    return x_start + direction * speed * t_s


def eval_exit_box_x(t_s: float, slot_index: int) -> float:
    """Position of finished boxed phone along exit conveyor crossing x=310.0 m every 6.000 s exact."""
    takt = float(load_spec()["factory"]["takt_s"])
    exit_x = float(load_spec()["factory"]["line_length_m"])
    speed = 0.30  # m/s steady output belt -> 1.80 m spacing between finished boxes!
    # Box `slot_index` crosses x = 310.0 m at t = slot_index * 6.0 s!
    t_cross = slot_index * takt
    return exit_x + (t_s - t_cross) * speed

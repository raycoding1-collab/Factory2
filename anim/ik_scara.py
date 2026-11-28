"""Closed-form analytic Inverse & Forward Kinematics for the 4-axis SCARA robot.

Coordinate convention (robot base frame):
  - Origin at base mounting center on table (z = 0).
  - Arm 1 rotates by J1 around +Z from +X axis, length L1.
  - Arm 2 rotates by J2 around +Z relative to Arm 1, length L2.
  - Quill translates vertically by J3 in [j3_min, 0.0] from top home z_quill_top.
  - End-effector rotates by J4 around +Z (world yaw = J1 + J2 + J4).
Angles are in degrees externally (matching industrial robot specs & line_spec.yaml),
linear positions in metres.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal
from spec.loader import load_spec


@dataclass(frozen=True)
class ScaraParams:
    l1: float
    l2: float
    quill_top_z: float
    j1_lim: tuple[float, float]
    j2_lim: tuple[float, float]
    j3_lim: tuple[float, float]
    j4_lim: tuple[float, float]
    v_max: tuple[float, float, float, float]
    a_max: tuple[float, float, float, float]
    j_max: tuple[float, float, float, float]

    @classmethod
    def from_spec(cls) -> "ScaraParams":
        r = load_spec()["robots"]["scara"]
        lim = r["limits"]
        m = r["motion"]
        return cls(
            l1=float(r["link1_m"]),
            l2=float(r["link2_m"]),
            quill_top_z=float(r["arm2_z_m"]) - 0.12,  # tool flange height at J3=0
            j1_lim=(float(lim["j1_deg"][0]), float(lim["j1_deg"][1])),
            j2_lim=(float(lim["j2_deg"][0]), float(lim["j2_deg"][1])),
            j3_lim=(float(lim["j3_m"][0]), float(lim["j3_m"][1])),
            j4_lim=(float(lim["j4_deg"][0]), float(lim["j4_deg"][1])),
            v_max=(float(m["j1_max_vel_dps"]), float(m["j2_max_vel_dps"]),
                   float(m["j3_max_vel_mps"]), float(m["j4_max_vel_dps"])),
            a_max=(float(m["j1_max_acc_dps2"]), float(m["j2_max_acc_dps2"]),
                   float(m["j3_max_acc_mps2"]), float(m["j4_max_acc_dps2"])),
            j_max=(float(m["j1_max_jerk_dps3"]), float(m["j2_max_jerk_dps3"]),
                   float(m["j3_max_jerk_mps3"]), float(m["j4_max_jerk_dps3"])),
        )


def fk_scara(
    j1_deg: float,
    j2_deg: float,
    j3_m: float,
    j4_deg: float,
    params: ScaraParams | None = None,
) -> tuple[float, float, float, float]:
    """Forward kinematics -> (x, y, z, yaw_deg) in robot base frame."""
    p = params or ScaraParams.from_spec()
    t1 = math.radians(j1_deg)
    t12 = math.radians(j1_deg + j2_deg)
    x = p.l1 * math.cos(t1) + p.l2 * math.cos(t12)
    y = p.l1 * math.sin(t1) + p.l2 * math.sin(t12)
    z = p.quill_top_z + j3_m
    yaw = j1_deg + j2_deg + j4_deg
    return x, y, z, yaw


def ik_scara(
    x: float,
    y: float,
    z: float,
    yaw_deg: float = 0.0,
    elbow: Literal["right", "left"] = "right",
    params: ScaraParams | None = None,
    check_limits: bool = True,
) -> tuple[float, float, float, float]:
    """Closed-form analytic IK -> (j1_deg, j2_deg, j3_m, j4_deg)."""
    p = params or ScaraParams.from_spec()
    r2 = x * x + y * y
    r = math.sqrt(r2)
    r_max = p.l1 + p.l2
    r_min = abs(p.l1 - p.l2)
    if r > r_max + 1e-6 or r < r_min - 1e-6:
        raise ValueError(
            f"SCARA target ({x:.4f}, {y:.4f}) radius {r:.4f} m outside [{r_min:.4f}, {r_max:.4f}] m"
        )

    cos_t2 = (r2 - p.l1 * p.l1 - p.l2 * p.l2) / (2.0 * p.l1 * p.l2)
    cos_t2 = max(-1.0, min(1.0, cos_t2))
    sin_t2_abs = math.sqrt(max(0.0, 1.0 - cos_t2 * cos_t2))
    sin_t2 = -sin_t2_abs if elbow == "right" else sin_t2_abs

    t2 = math.atan2(sin_t2, cos_t2)
    k1 = p.l1 + p.l2 * cos_t2
    k2 = p.l2 * sin_t2
    t1 = math.atan2(y, x) - math.atan2(k2, k1)

    j1_deg = math.degrees(t1)
    j2_deg = math.degrees(t2)
    # Normalize J1 to [-180, 180]
    j1_deg = ((j1_deg + 180.0) % 360.0) - 180.0
    j3_m = z - p.quill_top_z
    j4_deg = yaw_deg - (j1_deg + j2_deg)
    # Wrap J4 into [-180, 180] (well within +-360)
    j4_deg = ((j4_deg + 180.0) % 360.0) - 180.0

    if check_limits:
        for name, val, (lo, hi) in [
            ("J1", j1_deg, p.j1_lim),
            ("J2", j2_deg, p.j2_lim),
            ("J3", j3_m, p.j3_lim),
            ("J4", j4_deg, p.j4_lim),
        ]:
            if val < lo - 1e-6 or val > hi + 1e-6:
                raise ValueError(f"SCARA {name}={val:.4f} violates limit [{lo}, {hi}]")

    return j1_deg, j2_deg, j3_m, j4_deg

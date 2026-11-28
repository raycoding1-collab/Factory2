"""Closed-form analytic spherical-wrist IK & FK for the compact 6-axis robot.

Kinematics convention (matching ABB IRB 1100 4/0.58 geometry):
  - Base frame: +Z up, +X forward, +Y left.
  - J1: rotation about +Z at height d1 (shoulder pivot at (a1, 0, d1) in J1 frame).
  - J2: pitch about +Y at shoulder. At J2=0, upper arm (length a2) points straight UP (+Z).
        Positive J2 tilts upper arm FORWARD (+X).
  - J3: pitch about +Y at elbow. At J2=0, J3=0, forearm (length d4 along local +X,
        vertical offset a3 along local +Z) points FORWARD (+X).
        Positive J3 pitches forearm DOWNWARD (-Z).
  - Spherical wrist center W = elbow + a3*z_elbow + d4*x_elbow.
  - J4: roll about forearm axis (+X_3).
  - J5: pitch about +Y_4.
  - J6: roll about flange axis (+X_5), flange offset d6 along +X_6 (tool approach axis).

Every rotation matrix is orthonormal and FK(IK(T)) reproduces T to <1e-9 m.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence
import numpy as np
from spec.loader import load_spec


def _rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)


def _ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


@dataclass(frozen=True)
class SixAxisParams:
    d1: float
    a1: float
    a2: float
    a3: float
    d4: float
    d6: float
    limits_deg: tuple[tuple[float, float], ...]
    v_max: tuple[float, ...]
    a_max: tuple[float, ...]
    j_max: tuple[float, ...]

    @classmethod
    def from_spec(cls) -> "SixAxisParams":
        r = load_spec()["robots"]["six_axis"]
        dh = r["dh"]
        lim = r["limits"]
        m = r["motion"]
        return cls(
            d1=float(dh["d1_m"]),
            a1=float(dh["a1_m"]),
            a2=float(dh["a2_m"]),
            a3=float(dh["a3_m"]),
            d4=float(dh["d4_m"]),
            d6=float(dh["d6_m"]),
            limits_deg=tuple(
                (float(lim[f"j{i}_deg"][0]), float(lim[f"j{i}_deg"][1]))
                for i in range(1, 7)
            ),
            v_max=tuple(float(m[f"j{i}_max_vel_dps"]) for i in range(1, 7)),
            a_max=tuple(float(m[f"j{i}_max_acc_dps2"]) for i in range(1, 7)),
            j_max=tuple(float(m[f"j{i}_max_jerk_dps3"]) for i in range(1, 7)),
        )


def tool_down_rotation(yaw_deg: float = 0.0) -> np.ndarray:
    """Return 3x3 flange rotation R where flange +X points straight DOWN (-Z_world),
    and flange +Z points along yaw_deg in XY plane."""
    # Start with +X -> -Z, +Y -> +Y, +Z -> +X (i.e. Ry(+90 deg)), then rotate world Z by yaw
    return _rz(math.radians(yaw_deg)) @ _ry(math.pi / 2.0)


def fk_6axis_frames(
    joints_deg: Sequence[float],
    params: SixAxisParams | None = None,
) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Forward kinematics returning (position, 3x3 rotation) for every link frame."""
    p = params or SixAxisParams.from_spec()
    q = [math.radians(float(x)) for x in joints_deg]
    q1, q2, q3, q4, q5, q6 = q

    R1 = _rz(q1)
    p1 = np.array([0.0, 0.0, p.d1], dtype=np.float64)

    # Shoulder pivot
    p_sh = p1 + R1 @ np.array([p.a1, 0.0, 0.0])
    R2 = R1 @ _ry(q2)

    # Elbow pivot (upper arm points along local +Z of frame 2)
    p_el = p_sh + R2 @ np.array([0.0, 0.0, p.a2])
    R3 = R2 @ _ry(q3)

    # Wrist center W (forearm offset a3 along local +Z, length d4 along local +X)
    p_wc = p_el + R3 @ np.array([p.d4, 0.0, p.a3])

    # Spherical wrist: X-Y-X Euler (J4 about local X, J5 about local Y, J6 about local X)
    R4 = R3 @ _rx(q4)
    R5 = R4 @ _ry(q5)
    R6 = R5 @ _rx(q6)

    # Flange tip
    p_flange = p_wc + R6 @ np.array([p.d6, 0.0, 0.0])

    return {
        "base": (np.zeros(3), np.eye(3)),
        "j1": (p1, R1),
        "j2": (p_sh, R2),
        "j3": (p_el, R3),
        "j4": (p_wc, R4),
        "j5": (p_wc, R5),
        "j6": (p_wc, R6),
        "flange": (p_flange, R6),
    }


def fk_6axis(
    joints_deg: Sequence[float],
    params: SixAxisParams | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (flange_position_3, flange_rotation_3x3)."""
    frames = fk_6axis_frames(joints_deg, params)
    return frames["flange"]


def ik_6axis(
    pos: Sequence[float],
    rot: np.ndarray,
    params: SixAxisParams | None = None,
    elbow_up: bool = True,
    wrist_flip: bool = False,
    prev_joints_deg: Sequence[float] | None = None,
    check_limits: bool = True,
) -> tuple[float, float, float, float, float, float]:
    """Exact closed-form Pieper spherical-wrist IK -> (j1..j6) in degrees."""
    p = params or SixAxisParams.from_spec()
    P = np.asarray(pos, dtype=np.float64)
    R = np.asarray(rot, dtype=np.float64)

    # 1. Wrist center W = P - d6 * R[:, 0] (since flange offset is along local +X)
    W = P - p.d6 * R[:, 0]

    # 2. Base azimuth J1
    q1 = math.atan2(W[1], W[0])

    # Project W into J1 vertical plane (r along radial +X_1, s along +Z above shoulder)
    r = math.hypot(W[0], W[1]) - p.a1
    s = W[2] - p.d1

    # Effective forearm length from elbow to wrist center
    L_fore = math.hypot(p.d4, p.a3)
    phi_fore = math.atan2(p.a3, p.d4)  # angle of W above local +X_3

    dist2 = r * r + s * s
    dist = math.sqrt(dist2)
    if dist > p.a2 + L_fore + 1e-6 or dist < abs(p.a2 - L_fore) - 1e-6:
        raise ValueError(
            f"6-axis wrist center {W} at distance {dist:.4f} m unreachable "
            f"[{abs(p.a2 - L_fore):.4f}, {p.a2 + L_fore:.4f}]"
        )

    # Law of cosines on triangle (shoulder -> elbow -> wrist):
    # At q2=0, upper arm is +Z (angle 0 from +Z toward +X).
    # At q3=0, effective forearm is at angle (pi/2 - phi_fore) from upper arm toward +X.
    # Let gamma be angle from upper arm to forearm vector (elbow -> W):
    #   gamma = (pi/2 - phi_fore) + q3
    # Then dist^2 = a2^2 + L_fore^2 + 2*a2*L_fore*cos(gamma)
    cos_gamma = (dist2 - p.a2 * p.a2 - L_fore * L_fore) / (2.0 * p.a2 * L_fore)
    cos_gamma = max(-1.0, min(1.0, cos_gamma))
    sin_gamma_abs = math.sqrt(max(0.0, 1.0 - cos_gamma * cos_gamma))
    # elbow_up => forearm bends DOWNWARD relative to upper arm => gamma > 0
    sin_gamma = sin_gamma_abs if elbow_up else -sin_gamma_abs
    gamma = math.atan2(sin_gamma, cos_gamma)
    q3 = gamma - (math.pi / 2.0 - phi_fore)

    # Now solve q2:
    # r = a2*sin(q2) + L_fore*sin(q2 + gamma)
    # s = a2*cos(q2) + L_fore*cos(q2 + gamma)
    # Using angle-sum:
    # r = A*sin(q2) + B*cos(q2),  s = A*cos(q2) - B*sin(q2)
    # where A = a2 + L_fore*cos(gamma), B = L_fore*sin(gamma)
    A = p.a2 + L_fore * cos_gamma
    B = L_fore * sin_gamma
    q2 = math.atan2(r, s) - math.atan2(B, A)

    # 3. Spherical wrist orientation: R_wrist = R3^T @ R = Rx(q4) @ Ry(q5) @ Rx(q6)
    R3 = _rz(q1) @ _ry(q2 + q3)
    Rw = R3.T @ R

    # For Rw = Rx(q4) Ry(q5) Rx(q6):
    # Rw[0,0] = cos(q5)
    # Rw[1,0] = sin(q4)*sin(q5),  Rw[2,0] = -cos(q4)*sin(q5)
    # Rw[0,1] = sin(q5)*sin(q6),  Rw[0,2] = sin(q5)*cos(q6)
    c5 = max(-1.0, min(1.0, float(Rw[0, 0])))
    s5_abs = math.sqrt(max(0.0, 1.0 - c5 * c5))
    s5 = -s5_abs if wrist_flip else s5_abs
    q5 = math.atan2(s5, c5)

    if abs(s5) > 1e-7:
        if s5 > 0:
            q4 = math.atan2(Rw[1, 0], -Rw[2, 0])
            q6 = math.atan2(Rw[0, 1], Rw[0, 2])
        else:
            q4 = math.atan2(-Rw[1, 0], Rw[2, 0])
            q6 = math.atan2(-Rw[0, 1], -Rw[0, 2])
    else:
        # Wrist singularity (q5 ~ 0): preserve previous q4 if available
        q4 = math.radians(prev_joints_deg[3]) if prev_joints_deg is not None else 0.0
        # Rw = Rx(q4 + q6) when c5 > 0, or Rx(q4 - q6) @ Ry(pi)
        q46 = math.atan2(Rw[2, 1], Rw[1, 1])
        q6 = q46 - q4 if c5 > 0 else q4 - q46

    sol = [math.degrees(x) for x in (q1, q2, q3, q4, q5, q6)]
    # Normalize angles to [-180, 180] and keep continuous with prev_joints_deg if given
    for i in range(6):
        sol[i] = ((sol[i] + 180.0) % 360.0) - 180.0
        if prev_joints_deg is not None:
            while sol[i] - prev_joints_deg[i] > 180.0:
                sol[i] -= 360.0
            while sol[i] - prev_joints_deg[i] < -180.0:
                sol[i] += 360.0

    if check_limits:
        for i, (val, (lo, hi)) in enumerate(zip(sol, p.limits_deg), start=1):
            if val < lo - 1e-5 or val > hi + 1e-5:
                raise ValueError(f"6-axis J{i}={val:.3f} deg violates limit [{lo}, {hi}]")

    return (sol[0], sol[1], sol[2], sol[3], sol[4], sol[5])

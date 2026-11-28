"""Jerk-limited 7-segment S-curve trajectory generator (exact analytic form).

All robot axes, conveyors, gantries, drawers, and AGVs use this profile to
guarantee C2-continuous acceleration with bounded velocity, acceleration, and jerk.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence
import numpy as np


@dataclass(frozen=True)
class SCurveProfile:
    """Symmetric rest-to-rest 7-segment jerk-limited S-curve."""

    distance: float
    sign: float
    j_max: float
    a_lim: float
    v_lim: float
    t_j: float   # Duration of each jerk segment (segments 1, 3, 5, 7)
    t_a: float   # Duration of constant-acceleration plateau (segments 2, 6)
    t_v: float   # Duration of constant-velocity cruise (segment 4)

    @property
    def duration(self) -> float:
        return 4.0 * self.t_j + 2.0 * self.t_a + self.t_v

    def eval(self, t: float) -> tuple[float, float, float, float]:
        """Return (pos, vel, acc, jerk) at time t in [0, duration]."""
        T = self.duration
        if self.distance == 0.0 or T <= 0.0:
            return 0.0, 0.0, 0.0, 0.0
        if t <= 0.0:
            return 0.0, 0.0, 0.0, 0.0
        if t >= T:
            return self.sign * self.distance, 0.0, 0.0, 0.0

        tj, ta, tv = self.t_j, self.t_a, self.t_v
        j = self.j_max
        a_peak = j * tj

        # Segment boundaries
        t1 = tj
        t2 = tj + ta
        t3 = 2.0 * tj + ta
        t4 = t3 + tv
        t5 = t4 + tj
        t6 = t5 + ta

        # Precompute boundary states for forward half
        # End of seg 1 (t1)
        v1 = 0.5 * j * tj * tj
        p1 = (1.0 / 6.0) * j * tj ** 3

        # End of seg 2 (t2)
        v2 = v1 + a_peak * ta
        p2 = p1 + v1 * ta + 0.5 * a_peak * ta * ta

        # End of seg 3 (t3)
        v3 = v2 + a_peak * tj - 0.5 * j * tj * tj
        p3 = p2 + v2 * tj + 0.5 * a_peak * tj * tj - (1.0 / 6.0) * j * tj ** 3

        # End of seg 4 (t4)
        p4 = p3 + v3 * tv

        if t <= t1:
            dt = t
            jk = j
            ac = j * dt
            vl = 0.5 * j * dt * dt
            ps = (1.0 / 6.0) * j * dt ** 3
        elif t <= t2:
            dt = t - t1
            jk = 0.0
            ac = a_peak
            vl = v1 + a_peak * dt
            ps = p1 + v1 * dt + 0.5 * a_peak * dt * dt
        elif t <= t3:
            dt = t - t2
            jk = -j
            ac = a_peak - j * dt
            vl = v2 + a_peak * dt - 0.5 * j * dt * dt
            ps = p2 + v2 * dt + 0.5 * a_peak * dt * dt - (1.0 / 6.0) * j * dt ** 3
        elif t <= t4:
            dt = t - t3
            jk = 0.0
            ac = 0.0
            vl = v3
            ps = p3 + v3 * dt
        elif t <= t5:
            dt = t - t4
            jk = -j
            ac = -j * dt
            vl = v3 - 0.5 * j * dt * dt
            ps = p4 + v3 * dt - (1.0 / 6.0) * j * dt ** 3
        elif t <= t6:
            # Boundary at t5
            v5 = v3 - 0.5 * j * tj * tj
            p5 = p4 + v3 * tj - (1.0 / 6.0) * j * tj ** 3
            dt = t - t5
            jk = 0.0
            ac = -a_peak
            vl = v5 - a_peak * dt
            ps = p5 + v5 * dt - 0.5 * a_peak * dt * dt
        else:
            # Mirror from end (exact numerical symmetry)
            dt_rem = T - t
            jk = j
            ac = -j * dt_rem
            vl = 0.5 * j * dt_rem * dt_rem
            ps = self.distance - (1.0 / 6.0) * j * dt_rem ** 3

        s = self.sign
        return s * ps, s * vl, s * ac, s * jk

    def sample(self, times: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Vectorized evaluation over an array of times."""
        n = len(times)
        pos = np.empty(n, dtype=np.float64)
        vel = np.empty(n, dtype=np.float64)
        acc = np.empty(n, dtype=np.float64)
        jrk = np.empty(n, dtype=np.float64)
        for i, t in enumerate(times):
            pos[i], vel[i], acc[i], jrk[i] = self.eval(float(t))
        return pos, vel, acc, jrk


def plan_scurve(
    delta: float,
    v_max: float,
    a_max: float,
    j_max: float,
) -> SCurveProfile:
    """Compute time-optimal symmetric 7-segment S-curve for displacement delta."""
    sign = 1.0 if delta >= 0.0 else -1.0
    D = abs(float(delta))
    if D < 1e-12:
        return SCurveProfile(0.0, 1.0, j_max, 0.0, 0.0, 0.0, 0.0, 0.0)

    assert v_max > 0 and a_max > 0 and j_max > 0

    # Check if v_max can be reached while respecting a_max and j_max
    if v_max * j_max >= a_max * a_max:
        # Acceleration reaches a_max before velocity reaches v_max
        tj_v = a_max / j_max
        ta_v = (v_max / a_max) - tj_v
        d_min_v = v_max * (2.0 * tj_v + ta_v)
    else:
        # Velocity reaches v_max before acceleration reaches a_max
        tj_v = math.sqrt(v_max / j_max)
        ta_v = 0.0
        d_min_v = 2.0 * v_max * tj_v

    if D >= d_min_v:
        # Cruise phase exists (Cases 1 and 3)
        tj = tj_v
        ta = ta_v
        tv = (D - d_min_v) / v_max
        return SCurveProfile(D, sign, j_max, j_max * tj, v_max, tj, ta, tv)

    # No cruise phase (tv = 0): check if a_max is reached (Case 2 vs Case 4)
    tj_a = a_max / j_max
    d_min_a = 2.0 * a_max * tj_a * tj_a  # = 2 * a_max^3 / j_max^2
    if D >= d_min_a:
        # Case 2: reaches a_max, no cruise
        # D = a_max * (2*tj + ta) * (tj + ta) -> solve quadratic for ta >= 0
        # Let x = tj + ta -> a_max * (x + tj) * x = D -> x^2 + tj*x - D/a_max = 0
        tj = tj_a
        disc = tj * tj + 4.0 * D / a_max
        x = 0.5 * (-tj + math.sqrt(disc))
        ta = max(0.0, x - tj)
        v_peak = a_max * (tj + ta)
        return SCurveProfile(D, sign, j_max, a_max, v_peak, tj, ta, 0.0)
    else:
        # Case 4: short move, neither a_max nor v_max reached (pure 4-segment S-curve)
        tj = (D / (2.0 * j_max)) ** (1.0 / 3.0)
        a_peak = j_max * tj
        v_peak = j_max * tj * tj
        return SCurveProfile(D, sign, j_max, a_peak, v_peak, tj, 0.0, 0.0)


def plan_scurve_duration(
    delta: float,
    target_duration: float,
    v_max: float,
    a_max: float,
    j_max: float,
) -> SCurveProfile:
    """Plan an S-curve for displacement delta stretched to exact target_duration >= T_min.

    Uses binary search on uniform dynamic scaling alpha in (0, 1] applied to
    (v_max, a_max, j_max) so the motion stays smooth, symmetric, and strictly
    within all physical axis limits.
    """
    base = plan_scurve(delta, v_max, a_max, j_max)
    if base.distance < 1e-12 or target_duration <= base.duration + 1e-9:
        return base

    # Scaling v' = s*v, a' = s^2*a, j' = s^3*j scales duration EXACTLY by 1/s!
    s = base.duration / target_duration
    return SCurveProfile(
        distance=base.distance,
        sign=base.sign,
        j_max=base.j_max * (s ** 3),
        a_lim=base.a_lim * (s ** 2),
        v_lim=base.v_lim * s,
        t_j=base.t_j / s,
        t_a=base.t_a / s,
        t_v=base.t_v / s,
    )


def plan_synced_move(
    q_start: Sequence[float],
    q_end: Sequence[float],
    v_max: Sequence[float],
    a_max: Sequence[float],
    j_max: Sequence[float],
    min_duration: float = 0.0,
) -> tuple[float, list[SCurveProfile]]:
    """Plan synchronized multi-axis 7-segment S-curves so all axes start and stop together."""
    deltas = [float(b) - float(a) for a, b in zip(q_start, q_end)]
    raw = [
        plan_scurve(d, vm, am, jm)
        for d, vm, am, jm in zip(deltas, v_max, a_max, j_max)
    ]
    T = max([min_duration] + [p.duration for p in raw])
    synced = [
        plan_scurve_duration(d, T, vm, am, jm)
        for d, vm, am, jm in zip(deltas, v_max, a_max, j_max)
    ]
    return T, synced


class MultiAxisTrajectory:
    """Piecewise trajectory composed of synchronized S-curve moves and dwells,
    with optional industrial corner-zone blending between adjacent segments."""

    def __init__(self, n_axes: int, q_init: Sequence[float]):
        self.n_axes = n_axes
        self.q_init = np.array(q_init, dtype=np.float64)
        self.segments: list[dict] = []
        self.total_duration: float = 0.0

    def add_dwell(self, duration: float, label: str = "dwell") -> float:
        t0 = self.total_duration
        self.segments.append({
            "type": "dwell",
            "t0": t0,
            "t1": t0 + duration,
            "duration": duration,
            "label": label,
        })
        self.total_duration += duration
        return self.total_duration

    def add_move(
        self,
        q_target: Sequence[float],
        v_max: Sequence[float],
        a_max: Sequence[float],
        j_max: Sequence[float],
        min_duration: float = 0.0,
        overlap: float = 0.0,
        label: str = "move",
    ) -> float:
        """Append a synchronized multi-axis S-curve move from current end pose.

        `overlap` (seconds) allows industrial corner-blending where this move starts
        `overlap` seconds before the previous move finishes (superposition of S-curve
        displacements, which preserves C2 continuity!).
        """
        q_curr = self.end_pose()
        T, profiles = plan_synced_move(q_curr, q_target, v_max, a_max, j_max, min_duration)
        actual_overlap = min(overlap, self.total_duration, 0.45 * T)
        t0 = self.total_duration - actual_overlap
        t1 = t0 + T
        self.segments.append({
            "type": "move",
            "t0": t0,
            "t1": t1,
            "duration": T,
            "q_start": q_curr.copy(),
            "q_end": np.array(q_target, dtype=np.float64),
            "profiles": profiles,
            "label": label,
        })
        self.total_duration = max(self.total_duration, t1)
        return self.total_duration

    def end_pose(self) -> np.ndarray:
        q = self.q_init.copy()
        for seg in self.segments:
            if seg["type"] == "move":
                q += (seg["q_end"] - seg["q_start"])
        return q

    def eval(self, t: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Evaluate (pos, vel, acc) across all axes at time t."""
        q = self.q_init.copy()
        dq = np.zeros(self.n_axes, dtype=np.float64)
        ddq = np.zeros(self.n_axes, dtype=np.float64)
        for seg in self.segments:
            if seg["type"] != "move":
                continue
            t0, t1 = seg["t0"], seg["t1"]
            if t <= t0:
                continue
            elif t >= t1:
                q += (seg["q_end"] - seg["q_start"])
            else:
                dt = t - t0
                for i, prof in enumerate(seg["profiles"]):
                    p, v, a, _ = prof.eval(dt)
                    q[i] += p
                    dq[i] += v
                    ddq[i] += a
        return q, dq, ddq

    def sample(self, times: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        n = len(times)
        Q = np.empty((n, self.n_axes), dtype=np.float64)
        dQ = np.empty((n, self.n_axes), dtype=np.float64)
        ddQ = np.empty((n, self.n_axes), dtype=np.float64)
        for k, t in enumerate(times):
            Q[k], dQ[k], ddQ[k] = self.eval(float(t))
        return Q, dQ, ddQ

"""Unit tests proving SCARA (0.33 s) and 6-axis (0.42 s) standard 25x300x25 mm cycle times,
exact analytic FK/IK round-trip accuracy, joint-limit adherence, and C2 S-curve smoothness.
"""
import numpy as np
import pytest
from spec.loader import load_spec
from anim.profiles import plan_scurve, MultiAxisTrajectory
from anim.ik_scara import ScaraParams, ik_scara, fk_scara
from anim.ik_6axis import SixAxisParams, ik_6axis, fk_6axis, tool_down_rotation


def build_scara_standard_cycle():
    sp = ScaraParams.from_spec()
    z0, z1 = 0.120, 0.145  # 25 mm vertical lift
    # 300 mm horizontal span from y=-0.15 to y=+0.15 at x=0.15
    qA0 = ik_scara(0.15, -0.15, z0, 0.0, params=sp)
    qA1 = ik_scara(0.15, -0.15, z1, 0.0, params=sp)
    qB1 = ik_scara(0.15,  0.15, z1, 0.0, params=sp)
    qB0 = ik_scara(0.15,  0.15, z0, 0.0, params=sp)

    traj = MultiAxisTrajectory(4, qA0)
    traj.add_move(qA1, sp.v_max, sp.a_max, sp.j_max, overlap=0.0, label="up_out")
    traj.add_move(qB1, sp.v_max, sp.a_max, sp.j_max, overlap=0.011, label="across_out")
    traj.add_move(qB0, sp.v_max, sp.a_max, sp.j_max, overlap=0.011, label="down_out")
    traj.add_move(qB1, sp.v_max, sp.a_max, sp.j_max, overlap=0.0, label="up_ret")
    traj.add_move(qA1, sp.v_max, sp.a_max, sp.j_max, overlap=0.011, label="across_ret")
    traj.add_move(qA0, sp.v_max, sp.a_max, sp.j_max, overlap=0.011, label="down_ret")
    return traj, sp


def build_six_axis_standard_cycle():
    p6 = SixAxisParams.from_spec()
    R_down = tool_down_rotation(0.0)
    z0, z1 = 0.180, 0.205  # 25 mm vertical lift
    qA0 = ik_6axis((0.35, -0.15, z0), R_down, params=p6)
    qA1 = ik_6axis((0.35, -0.15, z1), R_down, params=p6, prev_joints_deg=qA0)
    qB1 = ik_6axis((0.35,  0.15, z1), R_down, params=p6, prev_joints_deg=qA1)
    qB0 = ik_6axis((0.35,  0.15, z0), R_down, params=p6, prev_joints_deg=qB1)

    traj = MultiAxisTrajectory(6, qA0)
    traj.add_move(qA1, p6.v_max, p6.a_max, p6.j_max, overlap=0.0, label="up_out")
    traj.add_move(qB1, p6.v_max, p6.a_max, p6.j_max, overlap=0.015, label="across_out")
    traj.add_move(qB0, p6.v_max, p6.a_max, p6.j_max, overlap=0.015, label="down_out")
    traj.add_move(qB1, p6.v_max, p6.a_max, p6.j_max, overlap=0.0, label="up_ret")
    traj.add_move(qA1, p6.v_max, p6.a_max, p6.j_max, overlap=0.015, label="across_ret")
    traj.add_move(qA0, p6.v_max, p6.a_max, p6.j_max, overlap=0.015, label="down_ret")
    return traj, p6


def test_scurve_c2_continuity_and_bounds():
    """Verify 7-segment S-curve hits exact distance, zero end vel/acc, and respects limits."""
    for dist in [0.002, 0.025, 0.300, 2.5]:
        prof = plan_scurve(dist, v_max=1.5, a_max=20.0, j_max=500.0)
        ts = np.linspace(0.0, prof.duration, 2000)
        p, v, a, j = prof.sample(ts)
        assert abs(p[0]) < 1e-12
        assert abs(p[-1] - dist) < 1e-9
        assert abs(v[0]) < 1e-12 and abs(v[-1]) < 1e-9
        assert abs(a[0]) < 1e-12 and abs(a[-1]) < 1e-9
        assert np.max(np.abs(v)) <= 1.5 + 1e-6
        assert np.max(np.abs(a)) <= 20.0 + 1e-6
        # Verify acceleration continuity (no step discontinuities)
        dt = ts[1] - ts[0]
        max_da_dt = np.max(np.abs(np.diff(a))) / dt
        assert max_da_dt <= 500.0 * 1.05


def test_scara_fk_ik_roundtrip():
    sp = ScaraParams.from_spec()
    for pt in [(0.15, -0.15, 0.12, 0.0), (0.15, 0.15, 0.145, 90.0), (0.24, 0.05, 0.10, -45.0)]:
        q = ik_scara(*pt, params=sp)
        fk = fk_scara(*q, params=sp)
        assert np.linalg.norm(np.array(pt[:3]) - np.array(fk[:3])) < 1e-9
        assert abs(((pt[3] - fk[3] + 180.0) % 360.0) - 180.0) < 1e-9


def test_six_axis_fk_ik_roundtrip():
    p6 = SixAxisParams.from_spec()
    for yaw in [0.0, 35.0, -90.0]:
        R = tool_down_rotation(yaw)
        for pos in [(0.35, -0.15, 0.18), (0.35, 0.15, 0.205), (0.42, 0.02, 0.24)]:
            q = ik_6axis(pos, R, params=p6)
            fp, fR = fk_6axis(q, params=p6)
            assert np.linalg.norm(np.array(pos) - fp) < 1e-9
            assert np.linalg.norm(R - fR) < 1e-9


def test_scara_standard_cycle_time():
    """Acceptance criterion: SCARA 25x300x25 mm cycle within +-5% of 0.33 s."""
    spec = load_spec()
    target = float(spec["robots"]["scara"]["target_cycle_s"])
    traj, sp = build_scara_standard_cycle()
    assert abs(traj.total_duration - target) / target <= 0.05, (
        f"SCARA cycle {traj.total_duration:.4f}s outside +-5% of {target}s"
    )
    # Check joint limits along entire sampled trajectory
    ts = np.linspace(0.0, traj.total_duration, 400)
    Q, dQ, ddQ = traj.sample(ts)
    lims = [sp.j1_lim, sp.j2_lim, sp.j3_lim, sp.j4_lim]
    for i, (lo, hi) in enumerate(lims):
        assert np.all((Q[:, i] >= lo - 1e-6) & (Q[:, i] <= hi + 1e-6))


def test_six_axis_standard_cycle_time():
    """Acceptance criterion: 6-axis 25x300x25 mm cycle within +-5% of 0.42 s."""
    spec = load_spec()
    target = float(spec["robots"]["six_axis"]["target_cycle_s"])
    traj, p6 = build_six_axis_standard_cycle()
    assert abs(traj.total_duration - target) / target <= 0.05, (
        f"6-axis cycle {traj.total_duration:.4f}s outside +-5% of {target}s"
    )
    ts = np.linspace(0.0, traj.total_duration, 400)
    Q, dQ, ddQ = traj.sample(ts)
    for i, (lo, hi) in enumerate(p6.limits_deg):
        assert np.all((Q[:, i] >= lo - 1e-5) & (Q[:, i] <= hi + 1e-5))

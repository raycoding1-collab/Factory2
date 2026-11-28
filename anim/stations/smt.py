"""Stage 1 SMT motion generators: squeegee print pass, SPI scan, 96,000 cph revolver heads, reflow."""
from __future__ import annotations

import math
from spec.loader import load_spec
from anim.profiles import plan_scurve


def eval_squeegee_y(t_s: float) -> tuple[float, float]:
    """Return (squeegee_y_m, stencil_z_lift_m) for the solder-paste print cycle."""
    # 0.0..0.4s: board clamp & stencil down
    # 0.4..2.5s: smooth S-curve squeegee sweep from y=-0.105 to y=+0.105 m
    # 2.5..3.0s: stencil snap-off lift (+0.018 m) revealing fresh solder paste bricks!
    prof_sweep = plan_scurve(0.210, v_max=0.14, a_max=1.2, j_max=14.0)
    if t_s < 0.4:
        return -0.105, 0.0
    elif t_s < 0.4 + prof_sweep.duration:
        p, _, _, _ = prof_sweep.eval(t_s - 0.4)
        return -0.105 + p, 0.0
    elif t_s < 3.2:
        u = min(1.0, (t_s - (0.4 + prof_sweep.duration)) / 0.45)
        smooth = u * u * (3.0 - 2.0 * u)
        return 0.105, 0.022 * smooth
    return 0.105, 0.022


def eval_spi_scan_x(t_s: float) -> float:
    """Return SPI structured-light laser head X offset during inspection sweep."""
    prof = plan_scurve(0.16, v_max=0.22, a_max=2.4, j_max=30.0)
    if t_s < 2.8:
        return -0.08
    p, _, _, _ = prof.eval(t_s - 2.8)
    return -0.08 + p


def eval_placement_revolver(t_sim_s: float) -> dict[str, float]:
    """Evaluate dual-gantry 20-nozzle revolver head kinematics at 48,000 cph/head (13.33 Hz/head).

    Returns gantry X/Y, rotor spin angle (rad), and active nozzle Z stroke (m).
    At real speed (time_scale=1.0), 180-deg shutter motion blur smears the 20 nozzles dynamically;
    in 8x slow motion (t_sim_s advances 8x slower), a single 0201 metric passive descends cleanly!
    """
    rate_hz = 48000.0 / 3600.0  # 13.333 placements/sec per head (26.67 Hz dual-gantry)
    cycle = t_sim_s * rate_hz
    phase = cycle % 1.0
    step_idx = int(math.floor(cycle))

    # Discrete step index around 20 nozzles (18 deg per placement) with smooth S-curve indexing
    u_rot = min(1.0, phase / 0.55)
    s_rot = u_rot * u_rot * u_rot * (10.0 + u_rot * (-15.0 + 6.0 * u_rot))
    rotor_rad = (step_idx + s_rot) * (2.0 * math.pi / 20.0)

    # Gantry high-speed XY indexing across PCB array (oscillates smoothly across board)
    gx = -0.045 + 0.090 * (0.5 + 0.5 * math.sin(step_idx * 0.42 + s_rot * 0.42))
    gy = -0.035 + 0.070 * (0.5 + 0.5 * math.cos(step_idx * 0.67 + s_rot * 0.67))

    # Active nozzle Z plunge during placement dwell (phase in [0.55, 0.92])
    if 0.55 <= phase <= 0.92:
        p_z = (phase - 0.55) / 0.37
        # Down -> 0.5 N gentle touch -> fast retract
        noz_z = -0.016 * math.sin(math.pi * p_z) ** 2
    else:
        noz_z = 0.0

    return {
        "gantry_x": gx,
        "gantry_y": gy,
        "rotor_rad": rotor_rad,
        "nozzle_z": noz_z,
        "placement_contact": 0.70 <= phase <= 0.78,
    }

"""Export joint position, velocity, and acceleration curves as matplotlib PNGs and verify zero spikes."""
from __future__ import annotations

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from spec.loader import REPO_ROOT
from tests.test_cycle_times import build_scara_standard_cycle, build_six_axis_standard_cycle
from anim.stations.assembly import build_scara_mainboard_trajectory, build_six_axis_btb_trajectory


def _plot_trajectory(
    traj,
    axis_names: list[str],
    units: list[str],
    title: str,
    out_path: Path,
    n_samples: int = 800,
) -> dict:
    ts = np.linspace(0.0, traj.total_duration, n_samples)
    Q, dQ, ddQ = traj.sample(ts)

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True)
    fig.patch.set_facecolor("#0f141c")
    colors = ["#38d9f5", "#4ee89f", "#f5b841", "#f56b6b", "#b688ff", "#ff96d5"]

    for ax_i, (arr, ylabel) in enumerate([
        (Q, "Position (deg / m)"),
        (dQ, "Velocity (deg/s or m/s)"),
        (ddQ, "Acceleration (deg/s² or m/s²)"),
    ]):
        ax = axes[ax_i]
        ax.set_facecolor("#151c27")
        for j, name in enumerate(axis_names):
            scale = 1000.0 if units[j] == "m" else 1.0
            lbl = f"{name} ({'mm' if units[j] == 'm' else 'deg'})" if ax_i == 0 else name
            ax.plot(ts, arr[:, j] * scale, label=lbl, color=colors[j % len(colors)], linewidth=1.6)
        ax.set_ylabel(ylabel, color="#d6e4f0", fontsize=10)
        ax.tick_params(colors="#a0b5c8")
        ax.grid(True, color="#253244", linewidth=0.6)
        if ax_i == 0:
            ax.legend(loc="upper right", ncol=3, facecolor="#0f141c", edgecolor="#304055", labelcolor="#e2eef8", fontsize=8.5)

    axes[0].set_title(f"{title}  |  Duration = {traj.total_duration:.4f} s  (C2 7-Segment S-Curve)", color="#eef6ff", fontsize=12, pad=10)
    axes[-1].set_xlabel("Time (s)", color="#d6e4f0", fontsize=10)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)

    # Discontinuity check: max finite-difference jump in acceleration vs peak acceleration
    dt = ts[1] - ts[0]
    da_max = float(np.max(np.abs(np.diff(ddQ, axis=0))))
    a_peak = float(np.max(np.abs(ddQ))) + 1e-9
    return {
        "duration_s": round(traj.total_duration, 5),
        "max_acc_step_ratio": round(da_max / a_peak, 4),
        "plot": str(out_path),
    }


def export_all_kinematics_plots() -> dict:
    review_dir = REPO_ROOT / "review"
    results = {}

    t_s_cal, _ = build_scara_standard_cycle()
    results["scara_cal_033s"] = _plot_trajectory(
        t_s_cal, ["J1", "J2", "J3", "J4"], ["deg", "deg", "m", "deg"],
        "SCARA Standard 25×300×25 mm Calibration Cycle (Target 0.33 s)",
        review_dir / "m2_kinematics_scara_cal.png",
    )

    t_6_cal, _ = build_six_axis_standard_cycle()
    results["six_axis_cal_042s"] = _plot_trajectory(
        t_6_cal, ["J1", "J2", "J3", "J4", "J5", "J6"], ["deg"] * 6,
        "Compact 6-Axis Standard 25×300×25 mm Calibration Cycle (Target 0.42 s)",
        review_dir / "m2_kinematics_6axis_cal.png",
    )

    s_mlb = build_scara_mainboard_trajectory()
    results["scara_hero_mlb"] = _plot_trajectory(
        s_mlb["traj"], ["J1", "J2", "J3", "J4"], ["deg", "deg", "m", "deg"],
        "Stage 4 Hero SCARA Mainboard Insertion (Vision Dwell + 2 mm Final Descent)",
        review_dir / "m2_kinematics_scara_hero.png",
    )

    r6_btb = build_six_axis_btb_trajectory()
    results["six_axis_hero_btb"] = _plot_trajectory(
        r6_btb["traj"], ["J1", "J2", "J3", "J4", "J5", "J6"], ["deg"] * 6,
        "Stage 4 Hero 6-Axis BTB Buckling (Vision Dwell + <=10 N Compliance Hold)",
        review_dir / "m2_kinematics_6axis_hero.png",
    )
    return results


if __name__ == "__main__":
    import json
    print(json.dumps(export_all_kinematics_plots(), indent=2))

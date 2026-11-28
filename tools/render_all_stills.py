#!/usr/bin/env python3
"""Render representative Milestone 4 review stills across all remaining shots (01..05, 07..10)
and run the Milestone 5 3-frame 4K Cycles benchmark (wide, macro, aging chamber).
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BLENDER_BIN = REPO_ROOT / "tools" / "blender" / "blender"


def render_single_still(shot_id: int, frame: int, out_png: Path, profile: str = "review", samples: int | None = None) -> float:
    tmp_dir = REPO_ROOT / "tmp" / f"still_s{shot_id:02d}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(BLENDER_BIN), "-b", "--python-exit-code", "1",
        "-P", str(REPO_ROOT / "render" / "render.py"),
        "--",
        "--shot", str(shot_id),
        "--profile", profile,
        "--frames", str(frame),
        "--out-dir", str(tmp_dir),
    ]
    if samples is not None:
        cmd += ["--samples", str(samples)]
    t0 = time.time()
    subprocess.run(cmd, check=True, cwd=str(REPO_ROOT))
    dt = time.time() - t0
    src = tmp_dir / f"frame_{frame:05d}.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    src.replace(out_png)
    return round(dt, 2)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    if mode == "stills":
        # One mid-action review still for every non-Shot06 shot (at 30 fps review profile)
        targets = [
            (1, 75, "m4_shot01_establishing.png"),
            (2, 55, "m4_shot02_paste_spi.png"),
            (3, 120, "m4_shot03_placement_8x.png"),
            (4, 65, "m4_shot04_reflow_wetting.png"),
            (5, 55, "m4_shot05_board_test.png"),
            (7, 45, "m4_shot07_dome_aoi.png"),
            (8, 60, "m4_shot08_final_test.png"),
            (9, 60, "m4_shot09_aging_chamber.png"),
            (10, 60, "m4_shot10_packaging_exit.png"),
        ]
        timings = {}
        for sid, fr, fname in targets:
            out = REPO_ROOT / "review" / fname
            dt = render_single_still(sid, fr, out, profile="draft", samples=10)
            timings[f"shot_{sid:02d}"] = {"frame": fr, "wall_s": dt, "path": str(out)}
            print(f"[m4 still] shot {sid:02d} -> {fname} ({dt:.1f}s)", flush=True)
        (REPO_ROOT / "review" / "m4_stills_timing.json").write_text(json.dumps(timings, indent=2), encoding="utf-8")
    elif mode == "benchmark":
        # 3 representative 4K frames: Shot 01 (wide), Shot 06 (macro), Shot 09 (aging chamber)
        samples = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        bench = {}
        for sid, fr, tag in [(1, 75, "wide_shot01"), (6, 164, "macro_shot06"), (9, 120, "aging_shot09")]:
            out = REPO_ROOT / "tmp" / f"bench4k_{tag}.png"
            dt = render_single_still(sid, fr, out, profile="final", samples=samples)
            size_mb = round(out.stat().st_size / (1024 * 1024), 2)
            bench[tag] = {"shot": sid, "frame": fr, "samples": samples, "wall_s": dt, "png16_mb": size_mb}
            print(f"[4K bench] {tag}: {dt:.1f}s, {size_mb} MB", flush=True)
        avg_s = sum(v["wall_s"] for v in bench.values()) / len(bench)
        avg_mb = sum(v["png16_mb"] for v in bench.values()) / len(bench)
        report = {
            "samples": samples,
            "frames": bench,
            "avg_sec_per_frame_2core": round(avg_s, 2),
            "avg_png16_mb": round(avg_mb, 2),
            "projected_2640f_2core_hours": round(2640 * avg_s / 3600.0, 2),
            "projected_2640f_20x_hours": round(2640 * avg_s / (3600.0 * 10.0), 2),
            "projected_disk_gb_2640f": round(2640 * avg_mb / 1024.0, 2),
        }
        (REPO_ROOT / "review" / "m5_benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("BENCHMARK REPORT:", json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()

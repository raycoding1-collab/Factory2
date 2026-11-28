"""Headless Blender single-worker shot builder & frame renderer.

Usage:
  ./tools/blender/blender -b --python-exit-code 1 -P render/render.py -- \\
      --shot 6 --profile review --frame-start 1 --frame-end 10 --skip-existing
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Build & render a Dark Factory shot in headless Blender")
    p.add_argument("--shot", type=int, required=True, help="Shot id 1..10")
    p.add_argument("--profile", default="review", choices=["draft", "review", "final"])
    p.add_argument("--lighting-mode", default=None, choices=["lights_out", "lit"])
    p.add_argument("--frame-start", type=int, default=None)
    p.add_argument("--frame-end", type=int, default=None)
    p.add_argument("--frames", type=str, default=None, help="Comma-separated frame list, e.g. 1,45,90")
    p.add_argument("--threads", type=int, default=None)
    p.add_argument("--fps", type=int, default=None)
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--width", type=int, default=None)
    p.add_argument("--height", type=int, default=None)
    p.add_argument("--out-dir", type=str, default=None)
    p.add_argument("--skip-existing", action="store_true")
    p.add_argument("--timing-json", type=str, default=None)
    return p.parse_args(argv)


def main() -> None:
    args = parse_args()
    mod_name = f"shots.shot_{args.shot:02d}"
    mod = importlib.import_module(mod_name)

    t_build0 = time.time()
    scene = mod.build_shot(
        profile_name=args.profile,
        lighting_mode=args.lighting_mode,
        threads=args.threads,
        fps_override=args.fps,
        samples_override=args.samples,
    )
    if args.width is not None:
        scene.render.resolution_x = int(args.width)
    if args.height is not None:
        scene.render.resolution_y = int(args.height)
    # Keep physical shutter exposure at true ~1/60 s (180 deg @ 30 fps) regardless of render fps
    scene.render.motion_blur_shutter = min(0.5, 0.5 * (float(scene.render.fps) / 30.0))
    t_build = time.time() - t_build0

    if args.out_dir:
        out_dir = Path(args.out_dir)
    else:
        out_dir = REPO_ROOT / "frames" / args.profile / f"shot_{args.shot:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.frames:
        frame_list = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    else:
        fs = args.frame_start if args.frame_start is not None else scene.frame_start
        fe = args.frame_end if args.frame_end is not None else scene.frame_end
        frame_list = list(range(max(scene.frame_start, fs), min(scene.frame_end, fe) + 1))

    rendered_times: list[dict] = []
    skipped = 0
    for fr in frame_list:
        out_file = out_dir / f"frame_{fr:05d}.png"
        if args.skip_existing and out_file.exists() and out_file.stat().st_size > 1024:
            skipped += 1
            continue
        scene.frame_set(fr)
        scene.render.filepath = str(out_file)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rendered_times.append({"frame": fr, "seconds": round(dt, 3), "path": str(out_file)})
        print(f"[shot {args.shot:02d} | {args.profile}] frame {fr:05d} rendered in {dt:.2f}s -> {out_file}", flush=True)

    summary = {
        "shot": args.shot,
        "profile": args.profile,
        "build_seconds": round(t_build, 3),
        "rendered_count": len(rendered_times),
        "skipped_count": skipped,
        "avg_seconds_per_frame": round(
            sum(r["seconds"] for r in rendered_times) / max(1, len(rendered_times)), 3
        ),
        "frames": rendered_times,
    }
    if args.timing_json:
        tp = Path(args.timing_json)
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("RENDER_SUMMARY:", json.dumps({k: v for k, v in summary.items() if k != "frames"}), flush=True)


if __name__ == "__main__":
    main()

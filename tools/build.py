#!/usr/bin/env python3
"""Single-command procedural Dark Factory build, render, audio & encode orchestrator.

Example:
  python tools/build.py --profile review --shot 6
  python tools/build.py --profile final --all --encode
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from spec.loader import load_spec
from render.parallel import render_shot_parallel
from audio.mix import mix_full_soundtrack


def main() -> None:
    p = argparse.ArgumentParser(description="Rebuild and render the Dark Factory smartphone line from scratch")
    p.add_argument("--profile", default="review", choices=["draft", "review", "final"])
    p.add_argument("--shot", type=int, default=None, help="Single shot id 1..10")
    p.add_argument("--all", action="store_true", help="Render all 10 shots")
    p.add_argument("--lighting-mode", default=None, choices=["lights_out", "lit"])
    p.add_argument("--chunks", type=int, default=20)
    p.add_argument("--max-concurrent", type=int, default=None)
    p.add_argument("--frame-start", type=int, default=None)
    p.add_argument("--frame-end", type=int, default=None)
    p.add_argument("--fps", type=int, default=None)
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--audio", action="store_true", help="Synthesize synced 48 kHz stereo soundtrack")
    p.add_argument("--encode", action="store_true", help="Encode final MP4 via render/encode.sh")
    p.add_argument("--out-mp4", default=None)
    args = p.parse_args()

    shots = list(range(1, 11)) if args.all else ([args.shot] if args.shot is not None else [])
    for sid in shots:
        print(f"=== Building & rendering Shot {sid:02d} ({args.profile}) ===", flush=True)
        render_shot_parallel(
            shot_id=sid,
            profile=args.profile,
            chunks=args.chunks,
            max_concurrent=args.max_concurrent,
            frame_start=args.frame_start,
            frame_end=args.frame_end,
            lighting_mode=args.lighting_mode,
            fps_override=args.fps,
            samples_override=args.samples,
        )

    if args.audio or args.encode:
        print("=== Synthesizing synced procedural soundtrack (-16 LUFS) ===", flush=True)
        ainfo = mix_full_soundtrack()
        print(json.dumps(ainfo, indent=2), flush=True)

    if args.encode:
        spec = load_spec()
        prof = spec["render_profiles"][args.profile]
        out_mp4 = args.out_mp4 or (
            "out/dark_factory_smartphone_line_4k60.mp4" if args.profile == "final" else f"out/edit_{args.profile}.mp4"
        )
        subprocess.run(
            [
                "bash", str(REPO_ROOT / "render" / "encode.sh"),
                args.profile, out_mp4, "out/soundtrack.wav",
                str(prof["width"]), str(prof["height"]), str(prof["fps"]),
            ],
            check=True,
            cwd=str(REPO_ROOT),
        )


if __name__ == "__main__":
    main()

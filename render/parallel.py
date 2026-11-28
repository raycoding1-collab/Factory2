"""Parallel chunked headless Blender renderer (20-way split, resumable, progress logging).

Splits each shot's frames into N chunks (default 20), calculates threads per worker so
concurrent_workers * threads ≈ available CPU cores, skips already-rendered frames, and logs progress.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from spec.loader import load_spec, get_shot

BLENDER_BIN = REPO_ROOT / "tools" / "blender" / "blender"


def split_into_chunks(frames: list[int], n_chunks: int) -> list[list[int]]:
    """Split frame numbers into up to n_chunks contiguous balanced ranges."""
    if not frames:
        return []
    k = min(max(1, n_chunks), len(frames))
    base, rem = divmod(len(frames), k)
    chunks = []
    idx = 0
    for i in range(k):
        sz = base + (1 if i < rem else 0)
        chunks.append(frames[idx : idx + sz])
        idx += sz
    return chunks


def render_shot_parallel(
    shot_id: int,
    profile: str = "review",
    chunks: int = 20,
    max_concurrent: int | None = None,
    frame_start: int | None = None,
    frame_end: int | None = None,
    lighting_mode: str | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
    out_dir: Path | None = None,
) -> dict:
    spec = load_spec()
    shot = get_shot(shot_id)
    prof = spec["render_profiles"][profile]
    fps = int(fps_override if fps_override is not None else prof["fps"])
    total_frames = max(1, int(round(float(shot["duration_s"]) * fps)))

    fs = max(1, frame_start if frame_start is not None else 1)
    fe = min(total_frames, frame_end if frame_end is not None else total_frames)
    target_dir = out_dir or (REPO_ROOT / "frames" / profile / f"shot_{shot_id:02d}")
    target_dir.mkdir(parents=True, exist_ok=True)

    # Filter out already-rendered frames (resumable!)
    missing = [
        fr for fr in range(fs, fe + 1)
        if not ((target_dir / f"frame_{fr:05d}.png").exists() and (target_dir / f"frame_{fr:05d}.png").stat().st_size > 1024)
    ]
    if not missing:
        print(f"[parallel] shot {shot_id:02d} ({profile}): all {fe - fs + 1} frames already exist — skipped.", flush=True)
        return {"shot": shot_id, "profile": profile, "rendered": 0, "skipped": fe - fs + 1, "wall_seconds": 0.0}

    cpu_count = os.cpu_count() or 2
    # Cap concurrency safely on small-core VMs so we don't OOM; honor full 20-way on >=20 core hosts
    conc = max_concurrent if max_concurrent is not None else min(chunks, max(1, cpu_count))
    threads_per_proc = max(1, cpu_count // conc)
    chunk_lists = split_into_chunks(missing, chunks)

    log_path = target_dir / "render_progress.json"
    t0 = time.time()
    progress = {
        "shot": shot_id,
        "profile": profile,
        "cpu_count": cpu_count,
        "chunks": len(chunk_lists),
        "max_concurrent": conc,
        "threads_per_process": threads_per_proc,
        "frames_total": fe - fs + 1,
        "frames_missing": len(missing),
        "chunks_done": 0,
        "status": "running",
    }
    log_path.write_text(json.dumps(progress, indent=2), encoding="utf-8")

    def _run_chunk(ci: int, flist: list[int]) -> tuple[int, float]:
        cmd = [
            str(BLENDER_BIN), "-b", "--python-exit-code", "1",
            "-P", str(REPO_ROOT / "render" / "render.py"),
            "--",
            "--shot", str(shot_id),
            "--profile", profile,
            "--frames", ",".join(str(x) for x in flist),
            "--threads", str(threads_per_proc),
            "--out-dir", str(target_dir),
            "--skip-existing",
        ]
        if lighting_mode:
            cmd += ["--lighting-mode", lighting_mode]
        if fps_override is not None:
            cmd += ["--fps", str(fps_override)]
        if samples_override is not None:
            cmd += ["--samples", str(samples_override)]
        ct0 = time.time()
        subprocess.run(cmd, check=True, cwd=str(REPO_ROOT))
        return ci, time.time() - ct0

    with ThreadPoolExecutor(max_workers=conc) as pool:
        futs = {pool.submit(_run_chunk, ci, fl): ci for ci, fl in enumerate(chunk_lists)}
        for fut in as_completed(futs):
            ci, cdt = fut.result()
            progress["chunks_done"] += 1
            progress["elapsed_s"] = round(time.time() - t0, 2)
            log_path.write_text(json.dumps(progress, indent=2), encoding="utf-8")
            print(f"[parallel] shot {shot_id:02d} chunk {ci + 1}/{len(chunk_lists)} done in {cdt:.1f}s", flush=True)

    wall = time.time() - t0
    progress["status"] = "completed"
    progress["wall_seconds"] = round(wall, 2)
    log_path.write_text(json.dumps(progress, indent=2), encoding="utf-8")
    return progress


def main() -> None:
    p = argparse.ArgumentParser(description="20-way chunked parallel headless Blender renderer")
    p.add_argument("--shot", type=int, required=True)
    p.add_argument("--profile", default="review", choices=["draft", "review", "final"])
    p.add_argument("--chunks", type=int, default=20)
    p.add_argument("--max-concurrent", type=int, default=None)
    p.add_argument("--frame-start", type=int, default=None)
    p.add_argument("--frame-end", type=int, default=None)
    p.add_argument("--lighting-mode", default=None, choices=["lights_out", "lit"])
    p.add_argument("--fps", type=int, default=None)
    p.add_argument("--samples", type=int, default=None)
    args = p.parse_args()
    res = render_shot_parallel(
        shot_id=args.shot,
        profile=args.profile,
        chunks=args.chunks,
        max_concurrent=args.max_concurrent,
        frame_start=args.frame_start,
        frame_end=args.frame_end,
        lighting_mode=args.lighting_mode,
        fps_override=args.fps,
        samples_override=args.samples,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

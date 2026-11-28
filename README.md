# Dark Factory Smartphone Production Line (Procedural 3D Animation)

Photoreal, physically accurate procedural 3D animation of one complete 310 m lights-out smartphone production line in Blender 5.2.5 LTS (Cycles + AgX), modeled on high-throughput smart-factory engineering specifications.

## Key Engineering Specifications (`spec/line_spec.yaml`)
- **Production Line**: 310.0 m end-to-end across 7 stages, 11 parallel lines in an 81,000 m² cleanroom hall (12 m bays, 0.90 m SMEMA conveyor height).
- **Heartbeat (TAKT)**: `6.0 s` exact (`600 phones/hour`), with line-balanced parallel slots (`40`-slot drawer board testers, `12`-slot back-cover curing presses, `8`-slot IP68 leak chambers, `49` in-house final test stations, `2 × 2,460`-unit aging chambers).
- **Unbranded Flagship Smartphone**: Original design measuring exact `151.1 × 71.8 × 8.06 mm`, `191 g`, flat 6.3-inch AMOLED, CNC anodized aluminum midframe, glass back with horizontal 3-lens pill visor, internal battery/mainboard/FPC/BTB/screws. Zero third-party logos anywhere.
- **Robotics & Motion**: Exact analytic closed-form IK (4-axis SCARA `350 mm` reach, `0.33 s` standard cycle; compact 6-axis `580 mm` reach, `0.42 s` standard cycle), jerk-limited C2 7-segment S-curves (`anim/profiles.py`), 90 ms vision dwell + 2 mm slow descent + `<=10 N` BTB force-controlled compliance press, verified zero BVH collisions.
- **Audio**: Procedural 48 kHz stereo machine soundscape (`audio/synth.py`, `audio/mix.py`) synced to `anim/takt.py` events and normalized to `-16 LUFS` (no music).

## Quick Start
Rebuild and render any shot from scratch (requires Blender 5.2 LTS in `tools/blender/` and `ffmpeg`):
```bash
# Single shot (e.g. Shot 6 Hero Assembly at review quality)
python3 tools/build.py --profile review --shot 6

# Full 10-shot render + procedural audio + H.264 encode
python3 tools/build.py --profile final --all --encode

# Toggle cleanroom lighting mode (lights_out | lit)
python3 tools/build.py --profile review --shot 6 --lighting-mode lit

# Run all verification tests (scale, cycle times, takt, BVH collisions, audio sync)
PYTHONPATH=. pytest -v tests/
```

## Documentation
- `spec/line_spec.yaml` — Single source of truth for all dimensions, kinematics, lookdev, shots, and audio.
- `ASSUMPTIONS.md` — Engineering rationale for every assumed value.
- `PROGRESS.md` — Milestone log, render benchmarks, and trade-offs.
- `review/` — Committed scale-test stills, kinematics curves, collision report, and milestone review stills.

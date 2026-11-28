# Project Progress — Dark Factory Smartphone Line

## Environment Detection (2026-11-28)
- **CPU**: 2 cores (`Intel(R) Xeon(R) CPU @ 2.30GHz`, 1 thread/core)
- **RAM**: 7.8 GiB (+ 8.0 GiB swap)
- **Disk**: 85 GiB free (overlay root)
- **GPU**: None (CPU-only Cycles rendering)
- **OS**: Ubuntu 24.04 Linux x86_64
- **Python**: 3.12.16 (host) / 3.13.13 (Blender bundled)
- **Blender**: `Blender 5.2.5 LTS` installed portably into `tools/blender/` (git-ignored)
- **ffmpeg**: `6.1.1-3ubuntu5` installed via `apt-get`, plus `fonts-inter` (SIL OFL)
- **EEVEE headless probe**: Software Mesa llvmpipe took `76.85 s` vs `2.86 s` for Cycles CPU (27× slower); all profiles therefore use Cycles CPU with OpenImageDenoise.

## Milestones
- [x] **Setup & Spec Verification**: Hardware detected, Section 9 sources verified, `spec/line_spec.yaml`, `ASSUMPTIONS.md`, and `README.md` written.
- [x] **Milestone 1 — Graybox & Scale Verification**:
  - Full 310.0 m line + 11 parallel cleanroom bays modeled procedurally.
  - Scale verification frame (`review/m1_scale_test.png`) and 310 m hall wide (`review/m1_graybox_line.png`) rendered and self-critiqued.
  - Measured in Blender (`review/m1_scale_report.json`): phone `0.1511 × 0.0718 × 0.00806 m` exact; 6-axis base `0.160 × 0.160 m`; placement module `1.00 × 2.23 × 1.45 m`; line length `310.0 m`; conveyor `0.90 m`.
  - Self-critique fixes applied: switched `esd_polycarbonate` to fast Fresnel architectural thin-glass (non-shadow-casting), disabled Light Tree emission sampling on distant LED/LOD glows, added HEPA ceiling tile grid, toned down distant LOD window glow, and fixed exact `1.00 × 2.23 × 1.45 m` placement roof bounds.
- [x] **Milestone 2 — Robots, Takt, Kinematics & Collisions**:
  - Exact analytic closed-form IK (`anim/ik_scara.py`, `anim/ik_6axis.py`) verified to `< 1e-9 m`.
  - 7-segment jerk-limited S-curves (`anim/profiles.py`) calibrated to `0.3293 s` (SCARA, target `0.33 s`) and `0.4205 s` (6-axis, target `0.42 s`).
  - Kinematics plots exported (`review/m2_kinematics_*.png`) confirming zero acceleration spikes.
  - Per-frame BVH collision test (`tests/test_collisions.py`, `review/m2_collision_report.json`): `0` collisions across 60 checked frames.
  - Procedural 48 kHz stereo soundtrack (`audio/mix.py`) verified at `-16 LUFS`, zero clipping, `<1 frame` sync.
  - All 14 unit tests passing (`pytest tests/`).
- [ ] **Milestone 3 — Lookdev**: 4 hero assembly cell review stills (`Shot 06` Beats A–D) + `lit` toggle test + self-critique.
- [ ] **Milestone 4 — All Shots (Review Quality) + Edit**: Keyframe review stills across all 10 shots + review edit verification.
- [ ] **Milestone 5 — Final Render & Release**: 3-frame benchmark, trade-off calculation for <=10h wall-clock target, parallel render, 4K H.264 encode, GitHub Release publish.

## Running Log
- `2026-11-28 10:16`: Environment detected; Blender 5.2.5 LTS, ffmpeg, Inter font, and Python packages installed.
- `2026-11-28 10:35`: Kinematics curves generated (0.3293 s SCARA / 0.4205 s 6-axis); M1 scale frame verified.
- `2026-11-28 10:43`: Applied Cycles Light Tree & thin-glass optimizations, fixed placement module exact 2.23 m depth; BVH collision check = 0 collisions; 14/14 pytest passing. Ready for Milestone 3 Lookdev.

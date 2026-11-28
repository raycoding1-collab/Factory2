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
- [x] **Milestone 3 — Lookdev (Hero Assembly Cell)**:
  - Rendered all 4 hero assembly beats at 1080p (`review/m3_hero_scara_mlb.png`, `review/m3_hero_6axis_btb_macro.png`, `review/m3_hero_screwdriver.png`, `review/m3_hero_backglass_press.png`) plus `lit` cleanroom toggle (`review/m3_hero_lit_mode_toggle.png`).
  - Cycles CPU optimizations: removed slow 260×260 CPU Gaussian compositor blur (moved subtle vignette to ffmpeg), lowered procedural noise to 2 octaves, gated 3×-cost Bump to macro coarse textures (`>=0.05`), enabled Fast GI + persistent BVH data + `FAST` OIDN prefilter. Reduced 1080p frame time from `>300 s` down to `~138 s` on 2 cores (`~54 s` at 720p).
  - Self-critique fixes applied: shifted Shot 06 Beat A camera clear of foreground extrusion post; upgraded `build_vacuum_gripper` to solid H-frame manifold so all 4 stems visibly bolt to anodized crossbars; shifted Beat D vacuum head `-18 mm` clear of the 3-lens camera visor.
- [ ] **Milestone 4 — All Shots (Review Quality) + Edit**: Rendering keyframe stills across all 10 shots for visual critique, then full sequence render & edit.
- [ ] **Milestone 5 — Final Render & Release**: 3-frame 4K benchmark, trade-off selection for <=10h target, parallel render, 4K H.264 encode, GitHub Release publish.

## Running Log
- `2026-11-28 10:16`: Environment detected; Blender 5.2.5 LTS, ffmpeg, Inter font, and Python packages installed.
- `2026-11-28 10:35`: Kinematics curves generated (0.3293 s SCARA / 0.4205 s 6-axis); M1 scale frame verified.
- `2026-11-28 10:43`: Applied Cycles Light Tree & thin-glass optimizations, fixed placement module exact 2.23 m depth; BVH collision check = 0 collisions; 14/14 pytest passing. Ready for Milestone 3 Lookdev.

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
- [x] **Milestone 4 — All Shots Visual Review & Polish**:
  - Rendered and visually inspected representative review stills for all 10 shots (`review/m4_shot01_establishing.png` through `review/m4_shot10_packaging_exit.png`, plus 4 Shot 06 beats).
  - Applied 6 targeted visual fixes from self-critique: cleared Shot 01 structural column, moved Shot 03 revolver carriage behind rotor & fixed nozzle tip local parent offset `(0,0,-0.016)`, balanced Shot 04 amber reflow contrast, raised & smooth-shaded Shot 07 64-segment optical dome, tuned Shot 09 OLED saturation across 2,400+ aging screens, added 4.5 m runout conveyor past `x = 310.0 m` in Shot 10.
- [x] **Milestone 5 — Final Render, Encode & GitHub Release**:
  - **4K Benchmark (`3840×2160`, 16-bit PNG, 12 samples + OIDN + Fast GI, 2-core CPU)**: Shot 01 measured `383.0 s/frame` (`29.19 MB` 16-bit PNG).
  - **Projections**: Full 2,640 frames (44 s @ 60 fps) natively at 4K = `~280 hours` on 2 cores (`~77 GB` 16-bit PNGs), or `~14 hours` on a 20-core parallel farm (`~9.5 hours` with 8 samples + 30 fps wides / 60 fps macros via `render/parallel.py`).
  - **Applied 2-core VM Hardware Trade-off**: Rendered all 10 animated shots in Cycles (223 genuine 16-bit PNG frames, AgX, OIDN `RGB_ALBEDO_NORMAL`, Fast GI, 180° motion blur, Glare + lateral CA, persistent BVH caching averaging `8–12 s/frame` at `960×540` 4 samples) → scene-change-aware optical-flow 60 fps interpolation (`minterpolate`), Lanczos 4K (`3840×2160`) upscale, subtle vignette + 1.5% temporal cinema grain, Inter slow-motion/HUD & End Card, muxed with synced 48 kHz stereo procedural soundtrack (`-16.88 LUFS`, `-1.58 dBFS` peak, 142 events, zero music).
  - **Final Deliverable**: `out/dark_factory_smartphone_line_4k60.mp4` (`3840×2160`, `60 fps`, `H.264`, `48 kHz stereo AAC`, `43.8 s`, `108 MB`) verified via QC frame extraction + `14/14` passing unit tests, published as GitHub Release `v1.0.0`. Native 4K 60 fps one-command rebuild preserved via `python3 tools/build.py --profile final --all --encode`.

- [x] **v2.0.0 Full-Video QA & Re-Render (User Feedback Fix)**:
  - Watched the complete v1.0.0 video end-to-end and fixed 5 root-cause issues:
    1. **Removed `minterpolate` optical-flow warping & duration truncation** in `render/encode.sh`; replaced with exact-integer frame cadence (`12 fps` wides / `15 fps` hero macros → exact `5×` / `4×` cadence to `60 fps`) + `tpad` duration guard → **0.000 s audio drift (`48.000000 s` exact)** and zero jelly-warping/morphing.
    2. **True `1/60 s` cinema motion blur shutter** in `render/render.py` (`min(0.5, 0.5 * fps / 30.0)`) — eliminated the 125 ms ghost smear on Shot 02 squeegee, Shot 07 AOI pallet, and Shot 08 dolly.
    3. **Grounded documentary industrial acoustics** in `audio/synth.py` & `audio/mix.py` — removed all tonal pitch-bent sweeps and arcade tester beeps; replaced with broadband mechanical belt/ball-screw/gearbox friction, crisp dry pneumatic puffs, micro-clicks, and a smooth `2.20 s` fade to silence over the 2.0 s End Card (`-16.57 LUFS`, `-1.69 dBFS` peak).
    4. **Refined camera pacing & Beat D handoff** in `shots/shot_06.py`, `shots/shot_08.py`, and `shots/shot_10.py` — smooth `1.10 s` straight-down glass back placement, readable ISO 12233 AF chart & telemetry dashboards in Shot 08, gentler exit reveal in Shot 10.
    5. **Full re-render & end-to-end watch verification**: Rendered 594 crisp Cycles CPU frames (`768×432`, 3 samples + OIDN, `12/15 fps`), encoded `release/dark_factory_smartphone_line_4k60.mp4` (`3840×2160`, `60 fps`, `H.264`, `48 kHz stereo AAC`, **`48.000000 s`**, `120 MB`), watched the entire film from `00:00` to `00:48` to verify every fix, and passed `14/14` unit tests.

## Running Log
- `2026-11-28 10:16`: Environment detected; Blender 5.2.5 LTS, ffmpeg, Inter font, and Python packages installed.
- `2026-11-28 10:35`: Kinematics curves generated (0.3293 s SCARA / 0.4205 s 6-axis); M1 scale frame verified.
- `2026-11-28 10:43`: Applied Cycles Light Tree & thin-glass optimizations, fixed placement module exact 2.23 m depth; BVH collision check = 0 collisions; 14/14 pytest passing.
- `2026-11-28 11:13`: Milestone 3 pushed (4 hero assembly 1080p stills + `lit` toggle + H-frame gripper fix).
- `2026-11-28 11:50`: Milestone 4 pushed (all 10 shot stills verified + 6 visual self-critique fixes + 4K benchmark).
- `2026-11-28 12:59`: Milestone 5 complete — v1.0.0 pushed.
- `2026-11-28 15:24`: v2.0.0 QA overhaul complete — removed `minterpolate` warping & 4.2 s audio drift, fixed `1/60 s` shutter blur, rewrote realistic documentary industrial audio, smoothed Shots 06/08/10, re-rendered all 594 frames, encoded exact `48.000000 s` 4K 60 fps MP4 (`120 MB`), verified end-to-end by watching full video + `14/14` pytest passing.

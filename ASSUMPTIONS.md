# Engineering Assumptions Log

Every engineering figure not explicitly provided in the ground-truth spec is documented here with its industrial rationale. All values are stored in `spec/line_spec.yaml` (single source of truth).

## 1. Hall & Line Layout
- **Hall bay width (line-to-line pitch): `12.0 m`** — Industry-standard cleanroom structural bay for high-density electronics lines, leaving ~2.2 m machine depth, ~1.8 m AGV aisle on each side, and maintenance clearance across 11 parallel lines (~132 m total width × ~336 m length across 3 floors = ~81,000 m² footprint).
- **Cleanroom ceiling height: `7.2 m`** — Standard clear height to HEPA fan-filter ceiling grid, providing space for overhead power/signal cable trays (`5.4 m`) and clean-air return ducting (`6.1 m`).
- **Conveyor working height: `0.90 m`** — SMEMA / IPC-HERMES-9852 standard electronics line transport height (`900 ± 25 mm`).
- **Line stage lengths summing to `310.0 m`**:
  - Stage 1 SMT: `64.0 m` (Loader `4.0`, Printer `2.2`, SPI `1.8`, Buffer `2.0`, 12-module Placement Bank `14.0`, Buffer `2.0`, Reflow `6.5`, AOI `3.5`, X-Ray `3.0`, Side-B SMT/Reflow `19.0`, Laser Depanel `6.0`).
  - Stage 2 Board Test: `32.0 m` (4 × 40-slot multi-channel drawer tester banks).
  - Stage 3 Reinforcement: `26.0 m` (EMI foam, steel stiffener plates, shock-absorbing pads).
  - Stage 4 Assembly & Back Cover: `54.0 m` (Midframe load, hero SCARA MLB insert, cameras/speakers, battery, hero 6-axis BTB buckling, hero torque screwdriving, hero AI adhesive dispensing, back glass placement + 12-slot pressure hold, curing/buffer).
  - Stage 5 Checks: `22.0 m` (8-slot parallel IP68 air-pressure decay leak tester + dome-light AI cosmetic AOI).
  - Stage 6 Final Test: `60.0 m` (49 in-house test stations: 6 power/charge, 14 shielded RF chambers, 7 audio, 10 camera AF/OIS calibration, 6 display optical, 6 IMU/sensor).
  - Stage 7 Aging → Packaging → Out: `52.0 m` (2 × 2,460-unit aging chambers `28.0 m`, final retest `6.0 m`, automated box packaging `12.0 m`, exit conveyor & AGV palletizer `6.0 m`).

## 2. Line Balance & Parallel Slots (TAKT = 6.0 s)
- **SMT Placement modules (`12` modules)**: A flagship smartphone mainboard carries ~1,400–1,600 SMD components (~750 per side). At 600 boards/h (1 every 6.0 s), required placement throughput is ~450,000 cph per side. At 96,000 cph nominal (~65% practical efficiency ≈ 62,400 cph), 8–12 modules easily maintain a 6.0 s takt.
- **Reflow oven length (`6.5 m`)**: Fits the 10-heating + 3-cooling zone SAC305 profile (peak 242 °C, 1–3 °C/s ramp, ~180 s thermal dwell at ~0.036 m/s belt speed).
- **Board test (`40` slots per bank)**: Assuming a 180 s full board functional/RF test + 30 s drawer swap = 210 s total, minimum parallel slots = `ceil(210 / 6.0) = 35 <= 40`.
- **Back-cover pressure hold (`12` parallel slots)**: 60 s curing hold requires `ceil(60 / 6.0) = 10` parallel press nests; 12 slots provide 20% index margin.
- **IP68 air-pressure leak test (`8` parallel chambers)**: 36 s pressurize/stabilize/decay test requires `ceil(36 / 6.0) = 6` parallel chambers; 8 chambers give transfer margin.
- **RF anechoic chambers (`14` stations)**: 48 s multi-band 5G/Wi-Fi 7/GNSS OTA test requires `ceil(48 / 6.0) = 8` parallel chambers; 14 stations allow multi-stage cellular + Wi-Fi/BT coverage within the 49 total test stations.
- **Aging chambers (`2,460` phones per chamber)**: Verified from press-tour source (2,460 phones/chamber, >2,400). At 6.0 s takt, 2,460 phones provide `2460 × 6.0 s = 14,760 s ≈ 4.1 hours` thermal/load burn-in per unit.

## 3. Smartphone & PCB Sub-Components (Original Unbranded Design)
- **Envelope**: Exact spec `151.1 × 71.8 × 8.06 mm`, `191 g`, 6.3-inch flat flexible AMOLED (`95.3%` screen-to-body ratio), anodized aluminum frame (`1.8 mm` wall), flat glass back.
- **Camera island**: Original unbranded horizontal pill visor (`56 × 24 × 2.4 mm`) with 3 recessed optical lenses, completely distinct from any commercial phone layout.
- **PCB Panel**: `2 × 2` panelized mainboard (`145 × 140 × 0.85 mm` with `8 mm` breakaway rails), matte black soldermask, ENIG gold pads, `0402` imperial and `0201` metric (`0.25 × 0.125 mm`) passives, stamped stainless shielding cans over BGA SoC.
- **BTB connectors**: `0.35 mm` fine-pitch class (`9.5 × 2.4 × 0.75 mm`), copper-polyimide FPC (`7.5 mm` wide, `0.18 mm` thick), pressed with `8.5 N` (strictly `<= 10 N` spec limit) and `0.45 mm` elastic seating compliance.
- **Micro-fasteners**: `M1.3` (`1.3 mm` thread diameter, `2.4 mm` head, `3.2 mm` length), 8 screws securing midframe shielding/brackets.
- **Retail packaging box**: `180 × 90 × 45 mm` matte dark-grey unbranded rigid box (matching standard non-charger flagship packaging dimensions from spec source).

## 4. Robotics & Motion Precision
- **SCARA arm links (`350 mm` reach)**: `L1 = 200 mm`, `L2 = 150 mm`, `Z` stroke `150 mm`, joint limits `J1 ±140°`, `J2 ±137°` (cleanroom), `J4 ±360°`. Axis velocity/acceleration/jerk calibrated so the standard `25 × 300 × 25 mm` pick-and-place test cycle executes in `0.33 s` (±5%).
- **Compact 6-axis DH parameters (`580 mm` reach)**: Spherical wrist (`d1 = 327 mm`, `a1 = 0 mm`, `a2 = 270 mm`, `a3 = 30 mm`, `d4 = 300 mm`, `d6 = 64 mm`), base `160 × 160 mm`, mass `21 kg`. Axis limits calibrated so the `25 × 300 × 25 mm` cycle executes in `0.42 s` (±5%).
- **Precision motion profile**: Vision dwell `90 ms` (middle of 50–150 ms range), final approach `2.0 mm` at `25 mm/s`, silicone vacuum cup compression `0.8 mm` on contact, BTB force-controlled hold `140 ms` at `8.5 N`.
- **Imperfection tolerances**: SMD placement scatter `±0.025 mm` (25 µm @ 3σ) and `±0.5°` yaw, ±4% material roughness/albedo variation per instance, subtle micro-roughness smudges on enclosure polycarbonate windows.

## 5. Audio & Render Settings
- **Audio**: Procedural 48 kHz stereo mix targeting `-16.0 LUFS` integrated, `-1.5 dBFS` peak ceiling, stereo panning derived from 3D world-to-camera horizontal projection. Slow-motion segments time-stretch / pitch-shift sounds proportionally to `time_scale`.
- **Render trade-offs**: Documented dynamically in `PROGRESS.md` after running the 3-frame benchmark on the VM's 2-core CPU.

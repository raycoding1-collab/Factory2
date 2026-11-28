# Assets & Licenses

All visual assets in this repository are either CC0 / procedurally generated in-repo or licensed under permissive open licenses, with zero third-party logos, wordmarks, or trademarked industrial designs.

- **Inter Font (`Inter-Regular.otf`, `Inter-SemiBold.otf`)**
  - Source: Debian/Ubuntu `fonts-inter` package (Rasmus Andersson, Inter 4.0)
  - License: SIL Open Font License 1.1 (OFL-1.1)
  - Usage: On-screen slow-motion labels, subtle station HUD, and End Card typography rendered via `ffmpeg drawtext` and procedural HMI textures.

- **Procedural Industrial Textures (`assets/textures/*.png`)**
  - Generated reproducibly by `build/textures.py`:
    - `hmi_dashboard.png` — Generic autonomous line controller telemetry UI
    - `oled_test_pattern.png` — Display colorimetry & uniformity optical test UI
    - `oled_aging_ui.png` — 45 °C burn-in aging test screen
    - `camera_af_chart.png` — ISO-12233-inspired resolution & color calibration chart
  - License: CC0 1.0 Universal (procedurally synthesized from scratch in Python/Pillow).

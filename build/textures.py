"""Procedural high-resolution industrial textures (no logos, 100% reproducible).

Generates:
  - assets/textures/hmi_dashboard.png      (unbranded factory telemetry dashboard)
  - assets/textures/oled_test_pattern.png  (RGB subpixel + display colorimetry test UI)
  - assets/textures/oled_aging_ui.png      (aging burn-in telemetry screen)
  - assets/textures/camera_af_chart.png    (ISO-style resolution & color calibration chart)
  - assets/textures/floor_markings.png     (subtle cleanroom ESD lane stencil)
"""
from __future__ import annotations

from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont
from spec.loader import REPO_ROOT

TEX_DIR = REPO_ROOT / "assets" / "textures"
INTER_FONT_PATHS = [
    "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in INTER_FONT_PATHS:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def generate_all_textures(force: bool = False) -> dict[str, Path]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    paths = {
        "hmi_dashboard": TEX_DIR / "hmi_dashboard.png",
        "oled_test_pattern": TEX_DIR / "oled_test_pattern.png",
        "oled_aging_ui": TEX_DIR / "oled_aging_ui.png",
        "camera_af_chart": TEX_DIR / "camera_af_chart.png",
    }
    if force or not paths["hmi_dashboard"].exists():
        _gen_hmi_dashboard(paths["hmi_dashboard"])
    if force or not paths["oled_test_pattern"].exists():
        _gen_oled_test_pattern(paths["oled_test_pattern"])
    if force or not paths["oled_aging_ui"].exists():
        _gen_oled_aging_ui(paths["oled_aging_ui"])
    if force or not paths["camera_af_chart"].exists():
        _gen_camera_af_chart(paths["camera_af_chart"])
    return paths


def _gen_hmi_dashboard(out: Path) -> None:
    W, H = 1024, 640
    img = Image.new("RGB", (W, H), (10, 16, 24))
    d = ImageDraw.Draw(img)

    # Top header bar
    d.rectangle([0, 0, W, 56], fill=(16, 26, 38))
    d.line([0, 56, W, 56], fill=(35, 195, 225), width=2)
    f_lg = _get_font(24)
    f_md = _get_font(18)
    f_sm = _get_font(14)
    f_num = _get_font(42)

    d.text((24, 15), "LINE 06 · AUTONOMOUS CELL CONTROLLER", fill=(215, 238, 248), font=f_lg)
    d.rounded_rectangle([W - 190, 12, W - 24, 44], radius=6, fill=(14, 90, 62), outline=(45, 225, 150), width=2)
    d.text((W - 168, 18), "AUTO · RUN", fill=(160, 255, 210), font=f_md)

    # KPI cards
    cards = [
        ("TAKT TIME", "6.00 s", (55, 220, 245)),
        ("RATE", "600 /h", (75, 235, 165)),
        ("FORCE CTRL", "8.4 N", (245, 190, 65)),
        ("YIELD", "99.2%", (95, 235, 180)),
    ]
    cw = 226
    for i, (lbl, val, col) in enumerate(cards):
        x0 = 24 + i * (cw + 18)
        d.rounded_rectangle([x0, 76, x0 + cw, 190], radius=8, fill=(16, 24, 34), outline=(38, 58, 78), width=2)
        d.text((x0 + 16, 90), lbl, fill=(125, 155, 175), font=f_sm)
        d.text((x0 + 16, 122), val, fill=col, font=f_num)

    # Left telemetry waveform graph (servo torque & dispensing pressure)
    gx0, gy0, gx1, gy1 = 24, 212, 650, 460
    d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=8, fill=(13, 20, 30), outline=(35, 55, 75), width=2)
    d.text((gx0 + 16, gy0 + 12), "CLOSED-LOOP FORCE & DISPENSE PRESSURE (LIVE)", fill=(165, 205, 225), font=f_sm)
    for gy in range(gy0 + 50, gy1 - 15, 36):
        d.line([gx0 + 18, gy, gx1 - 18, gy], fill=(24, 38, 52), width=1)
    pts1, pts2 = [], []
    for k in range(120):
        x = gx0 + 20 + k * (gx1 - gx0 - 40) / 119.0
        y1 = gy0 + 135 - 45 * math.sin(k * 0.14) - 18 * math.cos(k * 0.37)
        y2 = gy0 + 175 - 28 * math.sin(k * 0.09 + 1.2)
        pts1.append((x, y1))
        pts2.append((x, y2))
    d.line(pts1, fill=(45, 215, 245), width=3)
    d.line(pts2, fill=(245, 175, 55), width=2)

    # Right vision alignment crosshair panel
    vx0, vy0, vx1, vy1 = 670, 212, W - 24, 460
    d.rounded_rectangle([vx0, vy0, vx1, vy1], radius=8, fill=(12, 18, 26), outline=(40, 145, 175), width=2)
    d.text((vx0 + 14, vy0 + 12), "VISION ALIGN · 25 um 3s", fill=(140, 225, 245), font=f_sm)
    cx, cy = (vx0 + vx1) // 2, (vy0 + vy1) // 2 + 12
    for r in (22, 48, 76):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(35, 130, 160), width=1)
    d.line([cx - 90, cy, cx + 90, cy], fill=(45, 215, 245), width=1)
    d.line([cx, cy - 85, cx, cy + 85], fill=(45, 215, 245), width=1)
    d.rectangle([cx - 34, cy - 16, cx + 34, cy + 16], outline=(80, 245, 155), width=2)
    d.text((vx0 + 14, vy1 - 28), "dX +0.004 mm   dY -0.002 mm   OK", fill=(90, 245, 165), font=f_sm)

    # Bottom axis status bars
    d.rounded_rectangle([24, 480, W - 24, H - 20], radius=8, fill=(14, 22, 32), outline=(35, 55, 75), width=2)
    axes = [("J1", 0.62), ("J2", 0.78), ("J3", 0.45), ("J4", 0.30), ("J5", 0.52), ("J6", 0.24)]
    for i, (ax, frac) in enumerate(axes):
        bx = 44 + i * 158
        d.text((bx, 496), f"AXIS {ax} LOAD", fill=(145, 175, 195), font=f_sm)
        d.rectangle([bx, 524, bx + 132, 546], fill=(24, 38, 52), outline=(45, 75, 95), width=1)
        d.rectangle([bx + 2, 526, bx + 2 + int(128 * frac), 544], fill=(45, 205, 235))
        d.text((bx, 556), f"{int(frac * 100)}% · NOMINAL", fill=(110, 230, 185), font=f_sm)

    img.save(out)


def _gen_oled_test_pattern(out: Path) -> None:
    """Crisp display colorimetry & uniformity test pattern with subtle RGB subpixel structure."""
    W, H = 512, 1024
    img = Image.new("RGB", (W, H), (8, 10, 14))
    d = ImageDraw.Draw(img)

    # SMPTE-inspired industrial color patches + grayscale ramp + grid
    colors = [
        (235, 45, 55), (45, 220, 95), (45, 125, 245),
        (240, 215, 45), (45, 225, 230), (225, 65, 215),
    ]
    bw = W // 3
    bh = 150
    for i, col in enumerate(colors):
        r, c = divmod(i, 3)
        d.rectangle([c * bw + 6, r * bh + 6, (c + 1) * bw - 6, (r + 1) * bh - 6], fill=col)

    # Grayscale steps
    for i in range(8):
        v = int(20 + i * 33)
        x0 = int(i * W / 8)
        x1 = int((i + 1) * W / 8)
        d.rectangle([x0, 320, x1, 430], fill=(v, v, v))

    # Fine white geometric grid & concentric circles (autofocus & uniformity)
    d.rectangle([16, 452, W - 16, 860], fill=(12, 16, 22), outline=(180, 220, 245), width=2)
    for x in range(32, W - 16, 32):
        d.line([x, 452, x, 860], fill=(35, 75, 95), width=1)
    for y in range(468, 860, 32):
        d.line([16, y, W - 16, y], fill=(35, 75, 95), width=1)
    cx, cy = W // 2, 656
    for rad in (40, 90, 145, 195):
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(220, 240, 255), width=2)
    d.line([cx - 210, cy, cx + 210, cy], fill=(60, 225, 245), width=2)
    d.line([cx, cy - 190, cx, cy + 190], fill=(60, 225, 245), width=2)

    f_md = _get_font(22)
    d.text((34, 895), "DISPLAY OPTICS · 100% DCI-P3", fill=(190, 235, 250), font=f_md)
    d.text((34, 932), "dE < 0.42   1000 NIT   PASS", fill=(85, 245, 165), font=f_md)

    img.save(out)


def _gen_oled_aging_ui(out: Path) -> None:
    """High-contrast glowing burn-in test screen for the 2,460-unit aging chambers."""
    W, H = 256, 512
    img = Image.new("RGB", (W, H), (6, 14, 24))
    d = ImageDraw.Draw(img)
    # Bright cyan/blue/amber/green diagnostic blocks so racks look rich and varied
    d.rectangle([12, 14, W - 12, 95], fill=(22, 165, 220))
    d.rectangle([12, 110, W // 2 - 6, 235], fill=(45, 210, 145))
    d.rectangle([W // 2 + 6, 110, W - 12, 235], fill=(235, 155, 35))
    d.rectangle([12, 250, W - 12, 370], fill=(18, 42, 72), outline=(70, 215, 245), width=3)
    # Animated-looking diagonal stripes
    for k in range(-200, 320, 28):
        d.line([12 + k, 252, 12 + k + 90, 368], fill=(60, 200, 240), width=4)
    # Bottom progress bar
    d.rectangle([16, 405, W - 16, 435], fill=(18, 30, 44), outline=(85, 220, 240), width=2)
    d.rectangle([20, 409, int(W * 0.78), 431], fill=(80, 245, 165))
    f_sm = _get_font(18)
    d.text((22, 452), "BURN-IN 45C · PASS", fill=(195, 245, 255), font=f_sm)
    img.save(out)


def _gen_camera_af_chart(out: Path) -> None:
    """Unbranded ISO-12233-inspired camera autofocus & color calibration target."""
    W, H = 1024, 768
    img = Image.new("RGB", (W, H), (235, 238, 242))
    d = ImageDraw.Draw(img)

    # Border & corner alignment targets
    d.rectangle([18, 18, W - 18, H - 18], outline=(20, 24, 28), width=5)
    for cx, cy in [(120, 120), (W - 120, 120), (120, H - 120), (W - 120, H - 120), (W // 2, H // 2 - 40)]:
        # Siemens star-like wedges
        r = 68 if cx != W // 2 else 95
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(18, 20, 24), width=3)
        for deg in range(0, 360, 20):
            a0 = math.radians(deg)
            a1 = math.radians(deg + 10)
            pts = [
                (cx, cy),
                (cx + r * math.cos(a0), cy + r * math.sin(a0)),
                (cx + r * math.cos(a1), cy + r * math.sin(a1)),
            ]
            d.polygon(pts, fill=(18, 20, 24))
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(235, 238, 242))

    # Slanted-edge MTF squares
    for sx, sy in [(290, 160), (W - 350, 160), (290, 420), (W - 350, 420)]:
        pts = [(sx, sy + 6), (sx + 70, sy), (sx + 76, sy + 70), (sx + 6, sy + 76)]
        d.polygon(pts, fill=(18, 20, 24))

    # 12-patch color checker strip along bottom
    patches = [
        (115, 82, 68), (194, 150, 130), (98, 122, 157), (87, 108, 67),
        (133, 128, 177), (103, 189, 170), (214, 126, 44), (80, 91, 166),
        (193, 90, 99), (94, 60, 108), (157, 188, 64), (224, 163, 46),
    ]
    pw = 62
    x_start = (W - len(patches) * (pw + 6)) // 2
    for i, col in enumerate(patches):
        x0 = x_start + i * (pw + 6)
        d.rectangle([x0, H - 115, x0 + pw, H - 45], fill=col, outline=(25, 25, 28), width=2)

    img.save(out)

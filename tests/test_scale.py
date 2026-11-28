"""Scale verification tests checking exact real-world dimensions measured directly from Blender."""
import json
import subprocess
from pathlib import Path
from spec.loader import load_spec, REPO_ROOT

REPORT_PATH = REPO_ROOT / "review" / "m1_scale_report.json"
BLENDER_BIN = REPO_ROOT / "tools" / "blender" / "blender"


def _ensure_report() -> dict:
    if not REPORT_PATH.exists():
        subprocess.run(
            [str(BLENDER_BIN), "-b", "-P", str(REPO_ROOT / "tools" / "render_m1.py")],
            check=True,
            cwd=str(REPO_ROOT),
        )
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def test_phone_exact_dimensions():
    """Acceptance criterion: phone measures 151.1 x 71.8 x 8.06 mm in the scale frame."""
    spec = load_spec()["phone"]
    rep = _ensure_report()
    L, W, T = rep["phone_dims_m"]
    assert abs(L - float(spec["length_m"])) < 0.0002, f"Phone length {L} != {spec['length_m']}"
    assert abs(W - float(spec["width_m"])) < 0.0002, f"Phone width {W} != {spec['width_m']}"
    assert abs(T - float(spec["thickness_m"])) < 0.00015, f"Phone thickness {T} != {spec['thickness_m']}"


def test_six_axis_base_and_placement_module_scale():
    spec = load_spec()
    rep = _ensure_report()
    bx, by = rep["six_axis_base_m"]
    assert abs(bx - 0.160) < 0.002 and abs(by - 0.160) < 0.002
    pmL, pmD, pmH = rep["placement_mod_dims_m"]
    pm_spec = spec["machines"]["placement_module"]
    assert abs(pmL - float(pm_spec["length_m"])) < 0.04
    assert abs(pmD - float(pm_spec["depth_m"])) < 0.08
    assert abs(pmH - float(pm_spec["height_m"])) < 0.05


def test_line_310m_and_conveyor_height():
    spec = load_spec()
    rep = _ensure_report()
    ld = rep["line_dims"]
    assert abs(ld["length_m"] - float(spec["factory"]["line_length_m"])) < 0.05
    assert abs(ld["conveyor_top_z_m"] - float(spec["conveyor"]["working_height_m"])) < 0.005

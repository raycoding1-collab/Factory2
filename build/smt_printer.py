"""Stage 1 SMT: Solder-paste screen printer (squeegee + laser-cut stencil) & 3D SPI scanner."""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec, get_substation
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_cylinder,
    make_uv_plane,
    make_empty,
)
from build.lighting import add_cell_vision_light


def build_solder_printer_and_spi(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    detail: str = "hero",
) -> dict[str, bpy.types.Object]:
    """Build the stencil solder-paste printer + closed-loop 3D SPI machine at Stage 1."""
    col = collection or get_or_create_collection("Stage1_SMT_Printer")
    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    p_sub = get_substation("solder_printer")
    s_sub = get_substation("spi_3d")
    pm = spec["machines"]["solder_printer"]
    sm = spec["machines"]["spi"]

    xp = 0.5 * (float(p_sub["x_start_m"]) + float(p_sub["x_end_m"]))
    xs = 0.5 * (float(s_sub["x_start_m"]) + float(s_sub["x_end_m"]))

    out: dict[str, bpy.types.Object] = {}

    # --- 1. SOLDER PASTE SCREEN PRINTER ---
    p_root = make_empty("SolderPrinter_root", location=(xp, 0.0, 0.0), collection=col)
    L, D, H = float(pm["length_m"]), float(pm["depth_m"]), float(pm["height_m"])

    # Lower cabinet chassis (below conveyor z_work)
    make_beveled_box(
        "Printer_Base", (L, D, z_work - 0.05), location=(0.0, 0.0, 0.5 * (z_work - 0.05)),
        bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = p_root

    # Upper corner extrusion posts + canopy hood (open view inside for macro camera)
    for px in (-0.47 * L, 0.47 * L):
        for py in (-0.47 * D, 0.47 * D):
            make_beveled_box(
                f"Printer_Post_{px:.1f}_{py:.1f}", (0.055, 0.055, H - z_work + 0.05),
                location=(px, py, z_work - 0.05 + 0.5 * (H - z_work + 0.05)),
                bevel=0.003, segments=2, material=mats["extrusion_alu"], collection=col,
            ).parent = p_root

    make_beveled_box(
        "Printer_Roof", (L, D, 0.14), location=(0.0, 0.0, H - 0.07),
        bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = p_root

    # Laser-cut stainless steel SMT stencil framed above PCB
    st_sz = tuple(float(v) for v in pm["stencil_size_m"])
    stencil_frame = make_empty("Printer_Stencil", location=(0.0, 0.0, z_work + 0.004), parent=p_root, collection=col)
    for ftag, sz, loc in [
        ("L", (st_sz[0], 0.032, 0.018), (0.0, -0.5 * st_sz[1], 0.009)),
        ("R", (st_sz[0], 0.032, 0.018), (0.0, 0.5 * st_sz[1], 0.009)),
        ("F", (0.032, st_sz[1], 0.018), (-0.5 * st_sz[0], 0.0, 0.009)),
        ("B", (0.032, st_sz[1], 0.018), (0.5 * st_sz[0], 0.0, 0.009)),
    ]:
        make_beveled_box(
            f"Stencil_Frame_{ftag}", sz, location=loc, bevel=0.002, segments=2,
            material=mats["extrusion_alu"], collection=col,
        ).parent = stencil_frame

    # Thin stainless stencil foil with open center window revealing PCB pads & paste bricks
    for ftag, sz, loc in [
        ("foil_a", (st_sz[0] - 0.05, 0.21, 0.0005), (0.0, -0.185, 0.0003)),
        ("foil_b", (st_sz[0] - 0.05, 0.21, 0.0005), (0.0, 0.185, 0.0003)),
        ("foil_c", (0.20, 0.17, 0.0005), (-0.18, 0.0, 0.0003)),
        ("foil_d", (0.20, 0.17, 0.0005), (0.18, 0.0, 0.0003)),
    ]:
        make_beveled_box(
            f"Stencil_{ftag}", sz, location=loc, bevel=0.0, segments=0,
            material=mats["stainless_steel"], collection=col,
        ).parent = stencil_frame

    # Animated Squeegee Gantry Carriage (translates along Y across the stencil!)
    sq_w = float(pm["squeegee_width_m"])
    squeegee = make_empty("Printer_Squeegee", location=(0.0, -0.11, z_work + 0.035), parent=p_root, collection=col)
    make_beveled_box(
        "Squeegee_Bridge", (sq_w + 0.16, 0.075, 0.055), location=(0.0, 0.0, 0.085),
        bevel=0.003, segments=2, material=mats["anodized_alu_dark"], collection=col,
    ).parent = squeegee
    # 60-degree angled stainless steel doctor blade
    make_beveled_box(
        "Squeegee_Blade", (sq_w, 0.0025, 0.048), location=(0.0, 0.0, 0.016),
        rotation=(math.radians(30.0), 0.0, 0.0), bevel=0.0004, segments=1,
        material=mats["stainless_steel"], collection=col,
    ).parent = squeegee
    # Rolling bead of solder paste in front of squeegee blade
    make_cylinder(
        "Solder_Paste_Roll", radius=0.0065, depth=sq_w * 0.88, vertices=20, bevel=0.001,
        location=(0.0, 0.014, -0.022), rotation=(0.0, math.pi * 0.5, 0.0),
        material=mats["solder_paste_raw"], collection=col,
    ).parent = squeegee

    # HMI screen on front of printer
    make_uv_plane(
        "Printer_HMI", 0.36, 0.22, location=(-0.35, -0.5 * D - 0.012, 1.32),
        rotation=(math.radians(78.0), 0.0, 0.0), material=mats["hmi_dashboard"], collection=col,
    ).parent = p_root

    # Internal white-cyan vision lighting inside printer
    add_cell_vision_light("Printer_VisionLight", (xp, 0.0, H - 0.20), energy=36.0, size=0.65, color=(0.82, 0.95, 1.0))

    out["printer_root"] = p_root
    out["squeegee"] = squeegee
    out["stencil"] = stencil_frame

    # --- 2. 3D SPI (SOLDER PASTE INSPECTION) ---
    s_root = make_empty("SPI_root", location=(xs, 0.0, 0.0), collection=col)
    sL, sD, sH = float(sm["length_m"]), float(sm["depth_m"]), float(sm["height_m"])
    make_beveled_box(
        "SPI_Base", (sL, sD, z_work - 0.05), location=(0.0, 0.0, 0.5 * (z_work - 0.05)),
        bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = s_root
    make_beveled_box(
        "SPI_Hood", (sL, sD, sH - z_work - 0.12), location=(0.0, 0.0, z_work + 0.12 + 0.5 * (sH - z_work - 0.12)),
        bevel=0.010, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = s_root

    # Moving structured-light optical head + bright cyan laser scan line projected onto PCB!
    spi_head = make_empty("SPI_ScanHead", location=(-0.08, 0.0, z_work + 0.12), parent=s_root, collection=col)
    make_beveled_box(
        "SPI_OpticsBox", (0.14, 0.18, 0.12), location=(0.0, 0.0, 0.06),
        bevel=0.004, segments=2, material=mats["anodized_alu_dark"], collection=col,
    ).parent = spi_head
    make_beveled_box(
        "SPI_LaserLine", (0.003, float(sm["scan_line_width_m"]), 0.0012),
        location=(0.0, 0.0, -0.116), bevel=0.0, segments=0,
        material=mats["laser_beam_cyan"], collection=col,
    ).parent = spi_head

    # Stack light on SPI
    make_cylinder(
        "SPI_Stack", radius=0.028, depth=0.22, vertices=16, bevel=0.002,
        location=(0.42, -0.58, sH + 0.11), material=mats["stack_green"], collection=col,
    ).parent = s_root

    out["spi_root"] = s_root
    out["spi_head"] = spi_head
    return out

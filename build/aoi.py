"""Stage 1 AOI/X-Ray/Laser Depanel + modular 'Platform + Module' robotic cell enclosure builder."""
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


def build_modular_cell_enclosure(
    name: str,
    x_center: float,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    length_m: float | None = None,
    depth_m: float | None = None,
    height_m: float | None = None,
    open_front_window: bool = False,
    vision_energy: float = 34.0,
    stack_color: str = "stack_green",
) -> dict[str, bpy.types.Object]:
    """Build a standard Changping 'Platform + Module' cleanroom robotic cell enclosure.

    Includes:
      - Powder-coated steel base cabinet + machined aluminum tooling plate at table_height_m
      - 45x45 mm anodized aluminum extrusion corner posts & top frame
      - ESD polycarbonate side & front windows (removable/openable for hero macro shots)
      - Internal white-cyan LED bar vision lighting
      - 17-inch touchscreen HMI dashboard, red E-stop mushroom button, and stack light beacon
    """
    ac = load_spec()["machines"]["assembly_cell"]
    L = float(length_m or ac["length_m"])
    D = float(depth_m or ac["depth_m"])
    H = float(height_m or ac["height_m"])
    ep = float(ac["extrusion_profile_m"])
    t_h = float(ac["table_height_m"])
    w_t = float(ac["window_thickness_m"])

    root = make_empty(f"{name}_root", location=(x_center, 0.0, 0.0), collection=collection)

    # Lower equipment cabinet (power supplies, robot controller, pneumatics)
    make_beveled_box(
        f"{name}_base_cab", (L - 0.04, D - 0.06, t_h - 0.04),
        location=(0.0, 0.0, 0.5 * (t_h - 0.04)), bevel=0.008, segments=2,
        material=mats["powder_steel_dark"], collection=collection,
    ).parent = root

    # Machined aluminum optical/robot mounting breadboard table
    make_beveled_box(
        f"{name}_table", (L - 0.02, D - 0.04, 0.032),
        location=(0.0, 0.0, t_h - 0.016), bevel=0.003, segments=2,
        material=mats["anodized_alu_silver"], collection=collection,
    ).parent = root

    # 4 vertical 45x45 mm aluminum extrusion frame posts
    upper_h = H - t_h
    for ix, px in enumerate((-0.5 * L + 0.03, 0.5 * L - 0.03)):
        for iy, py in enumerate((-0.5 * D + 0.03, 0.5 * D - 0.03)):
            make_beveled_box(
                f"{name}_post_{ix}_{iy}", (ep, ep, upper_h),
                location=(px, py, t_h + 0.5 * upper_h), bevel=0.003, segments=2,
                material=mats["extrusion_alu"], collection=collection,
            ).parent = root

    # Top extrusion frame & HEPA mini-hood canopy
    make_beveled_box(
        f"{name}_canopy", (L, D, 0.14), location=(0.0, 0.0, H - 0.07),
        bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=collection,
    ).parent = root

    # Internal overhead LED vision bar fixture
    make_beveled_box(
        f"{name}_led_bar", (L * 0.72, 0.08, 0.025), location=(0.0, 0.0, H - 0.155),
        bevel=0.002, segments=1, material=mats["vision_light_cyan"], collection=collection,
    ).parent = root
    if vision_energy > 0.0:
        add_cell_vision_light(
            f"{name}_VisionLight", (x_center, 0.0, H - 0.19),
            energy=vision_energy, size=L * 0.65, color=(0.76, 0.94, 1.0),
        )

    # Rear & Front ESD Polycarbonate Windows (thin architectural glass, no shadow-ray stall)
    w_rear = make_beveled_box(
        f"{name}_win_rear", (L - 0.12, w_t, upper_h - 0.18),
        location=(0.0, 0.5 * D - 0.03, t_h + 0.5 * (upper_h - 0.14)),
        bevel=0.001, segments=1, material=mats["esd_polycarbonate"], collection=collection,
    )
    w_rear.visible_shadow = False
    w_rear.parent = root

    if not open_front_window:
        w_front = make_beveled_box(
            f"{name}_win_front", (L - 0.12, w_t, upper_h - 0.18),
            location=(0.0, -0.5 * D + 0.03, t_h + 0.5 * (upper_h - 0.14)),
            bevel=0.001, segments=1, material=mats["esd_polycarbonate"], collection=collection,
        )
        w_front.visible_shadow = False
        w_front.parent = root

    # Front right 17-inch HMI touchscreen + mounting arm + red E-stop button
    hmi_w, hmi_h = float(ac["hmi_size_m"][0]), float(ac["hmi_size_m"][1])
    hmi_bezel = make_beveled_box(
        f"{name}_hmi_bezel", (hmi_w + 0.024, 0.026, hmi_h + 0.024),
        location=(0.5 * L - 0.24, -0.5 * D - 0.035, 1.44),
        rotation=(math.radians(-10.0), 0.0, 0.0), bevel=0.004, segments=2,
        material=mats["anodized_alu_dark"], collection=collection,
    )
    hmi_bezel.parent = root
    make_uv_plane(
        f"{name}_hmi_screen", hmi_w, hmi_h,
        location=(0.5 * L - 0.24, -0.5 * D - 0.049, 1.44),
        rotation=(math.radians(80.0), 0.0, 0.0),
        material=mats["hmi_dashboard"], collection=collection,
    ).parent = root

    # E-Stop housing & mushroom cap
    make_beveled_box(
        f"{name}_estop_box", (0.068, 0.045, 0.068),
        location=(-0.5 * L + 0.12, -0.5 * D - 0.02, 1.12), bevel=0.004, segments=2,
        material=mats["stack_amber"], collection=collection,
    ).parent = root
    make_cylinder(
        f"{name}_estop_btn", radius=0.020, depth=0.022, vertices=18, bevel=0.004,
        location=(-0.5 * L + 0.12, -0.5 * D - 0.052, 1.12),
        rotation=(math.pi * 0.5, 0.0, 0.0), material=mats["stack_red"], collection=collection,
    ).parent = root

    # Top stack light tower (stem + glowing LED lens)
    make_cylinder(
        f"{name}_stack_pole", radius=0.010, depth=0.14, vertices=12, bevel=0.001,
        location=(-0.5 * L + 0.08, -0.5 * D + 0.08, H + 0.07),
        material=mats["stainless_steel"], collection=collection,
    ).parent = root
    stack_led = make_cylinder(
        f"{name}_stack_led", radius=0.028, depth=0.18, vertices=18, bevel=0.003,
        location=(-0.5 * L + 0.08, -0.5 * D + 0.08, H + 0.22),
        material=mats[stack_color], collection=collection,
    )
    stack_led.parent = root

    return {"root": root, "stack_led": stack_led}


def build_aoi_and_depanel(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build Stage 1 3D AOI strobe inspector, inline BGA X-Ray, and laser depaneling cells."""
    col = collection or get_or_create_collection("Stage1_AOI_Depanel")
    z_work = float(load_spec()["conveyor"]["working_height_m"])

    aoi_sub = get_substation("aoi_3d")
    xa = 0.5 * (float(aoi_sub["x_start_m"]) + float(aoi_sub["x_end_m"]))
    aoi_cell = build_modular_cell_enclosure(
        "AOI_3D", xa, mats, col, length_m=1.65, depth_m=1.55, height_m=1.68,
        open_front_window=True, vision_energy=45.0, stack_color="stack_cyan",
    )

    # Multi-angle RGB+White AOI dome strobe ring over PCB
    strobe_ring = make_cylinder(
        "AOI_StrobeRing", radius=0.14, depth=0.045, vertices=28, bevel=0.003,
        location=(xa, 0.0, z_work + 0.22), material=mats["vision_light_cyan"], collection=col,
    )

    # Inline BGA X-Ray shielded cabinet
    xr_sub = get_substation("xray_bga")
    xx = 0.5 * (float(xr_sub["x_start_m"]) + float(xr_sub["x_end_m"]))
    xr_root = make_empty("XRay_BGA_root", location=(xx, 0.0, 0.0), collection=col)
    make_beveled_box(
        "XRay_LeadCabinet", (2.4, 1.65, 2.05), location=(0.0, 0.0, 1.025),
        bevel=0.012, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = xr_root
    make_cylinder(
        "XRay_Beacon", radius=0.032, depth=0.22, vertices=16, bevel=0.002,
        location=(-0.95, -0.72, 2.16), material=mats["stack_amber"], collection=col,
    ).parent = xr_root

    # Laser depaneling cell
    dp_sub = get_substation("laser_depanel")
    xd = 0.5 * (float(dp_sub["x_start_m"]) + float(dp_sub["x_end_m"]))
    dp_cell = build_modular_cell_enclosure(
        "Laser_Depanel", xd, mats, col, length_m=2.6, depth_m=1.65, height_m=2.10,
        open_front_window=False, vision_energy=24.0, stack_color="stack_green",
    )

    return {"aoi_root": aoi_cell["root"], "aoi_strobe": strobe_ring, "xray_root": xr_root, "depanel_root": dp_cell["root"]}

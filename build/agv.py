"""5G-dispatched Autonomous Guided Vehicle (AGV) with safety LiDAR and material magazine rack."""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_cylinder,
    make_empty,
)


def build_agv(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    location: tuple[float, float, float] = (0.0, 3.4, 0.0),
    with_rack: bool = True,
) -> bpy.types.Object:
    """Build a low-profile 5G smart-factory AGV cart with LiDAR sensor and cyan status strips."""
    col = collection or get_or_create_collection("Logistics_AGV")
    ag = load_spec()["machines"]["agv"]
    L, W, H = float(ag["length_m"]), float(ag["width_m"]), float(ag["height_m"])

    root = make_empty(name, location=location, collection=col)

    # Low-profile chamfered chassis
    make_beveled_box(
        f"{name}_chassis", (L, W, H - 0.06), location=(0.0, 0.0, 0.06 + 0.5 * (H - 0.06)),
        bevel=0.018, segments=3, material=mats["powder_steel_dark"], collection=col,
    ).parent = root

    # Brushed aluminum top lifting deck
    make_beveled_box(
        f"{name}_lift_deck", (L * 0.86, W * 0.86, 0.028), location=(0.0, 0.0, H + 0.014),
        bevel=0.004, segments=2, material=mats["anodized_alu_silver"], collection=col,
    ).parent = root

    # Front & Rear glowing cyan autonomous status light bars + safety LiDAR puck
    for sx_s, stag in [(-1.0, "F"), (1.0, "R")]:
        make_beveled_box(
            f"{name}_led_{stag}", (0.016, W * 0.72, 0.022),
            location=(sx_s * (0.5 * L + 0.002), 0.0, 0.22), bevel=0.002, segments=1,
            material=mats["vision_light_cyan"], collection=col,
        ).parent = root
        make_cylinder(
            f"{name}_lidar_{stag}", radius=0.036, depth=0.052, vertices=20, bevel=0.003,
            location=(sx_s * (0.5 * L - 0.04), 0.0, 0.12),
            material=mats["anodized_alu_dark"], collection=col,
        ).parent = root

    # 4 omnidirectional drive wheels
    for wx in (-0.34 * L, 0.34 * L):
        for wy in (-0.42 * W, 0.42 * W):
            make_cylinder(
                f"{name}_wheel_{wx:.1f}_{wy:.1f}", radius=0.065, depth=0.045, vertices=18, bevel=0.004,
                location=(wx, wy, 0.065), rotation=(math.pi * 0.5, 0.0, 0.0),
                material=mats["drag_chain_black"], collection=col,
            ).parent = root

    # Optional ESD SMT reel / smartphone tray material rack riding on top of AGV
    if with_rack:
        rh = float(ag["rack_height_m"]) - H
        for px in (-0.40 * L, 0.40 * L):
            for py in (-0.40 * W, 0.40 * W):
                make_beveled_box(
                    f"{name}_rpost_{px:.1f}_{py:.1f}", (0.032, 0.032, rh),
                    location=(px, py, H + 0.028 + 0.5 * rh), bevel=0.002, segments=1,
                    material=mats["extrusion_alu"], collection=col,
                ).parent = root
        for sh_i in range(4):
            sz = H + 0.14 + sh_i * (rh / 4.0)
            make_beveled_box(
                f"{name}_shelf_{sh_i}", (L * 0.84, W * 0.82, 0.018),
                location=(0.0, 0.0, sz), bevel=0.002, segments=1,
                material=mats["esd_pallet_carrier"], collection=col,
            ).parent = root

    return root

"""Stage 1 SMT: High-speed dual-gantry 96,000 cph placement modules (exact 1.00 x 2.23 x 1.45 m).

Each hero module includes:
  - Exact 1.00 m (along X) x 2.23 m (along Y) x 1.45 m (H) envelope
  - Dual linear-motor gantries with 20-nozzle revolver heads (48,000 cph each = 96,000 cph)
  - 80 x 8 mm intelligent tape feeder slots (40 front + 40 rear) with advancing reels
  - Precision optical component alignment cameras & internal coaxial cyan vision lights
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec, get_substation
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_cylinder,
    make_empty,
    link_object,
)
from build.lighting import add_cell_vision_light


def build_revolver_head(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> dict[str, bpy.types.Object]:
    """Build a 20-nozzle high-speed rotary collect-and-place revolver head."""
    pm = load_spec()["machines"]["placement_module"]
    n_noz = int(pm["nozzles_per_head"])
    r_rev = float(pm["revolver_radius_m"])
    h_rev = float(pm["revolver_height_m"])
    l_noz = float(pm["nozzle_length_m"])

    root = make_empty(name, location=location, collection=collection)

    # Linear motor Z/X carriage block BEHIND revolver (+Y) so 20-nozzle drum is unobstructed from front!
    make_beveled_box(
        f"{name}_carriage", (0.105, 0.085, 0.145), location=(0.0, 0.072, 0.115),
        bevel=0.004, segments=2, material=mats["anodized_alu_dark"], collection=collection,
    ).parent = root

    # Spinning 20-segment rotor drum (spins around Z!)
    rotor = make_empty(f"{name}_rotor", location=(0.0, 0.0, 0.055), parent=root, collection=collection)
    make_cylinder(
        f"{name}_drum", radius=r_rev, depth=h_rev * 0.55, vertices=32, bevel=0.002,
        location=(0.0, 0.0, 0.045), material=mats["anodized_alu_silver"], collection=collection,
    ).parent = rotor

    make_cylinder(
        f"{name}_top_cap", radius=r_rev * 0.82, depth=0.032, vertices=28, bevel=0.002,
        location=(0.0, 0.0, 0.095), material=mats["gripper_black_anodized"], collection=collection,
    ).parent = rotor

    # 20 radially arranged precision vacuum nozzles around circumference
    nozzles = []
    for i in range(n_noz):
        ang = 2.0 * math.pi * (i / n_noz)
        nx = (r_rev - 0.004) * math.cos(ang)
        ny = (r_rev - 0.004) * math.sin(ang)
        # Spring barrel + micro-ceramic nozzle tip
        barrel = make_cylinder(
            f"{name}_noz_barrel_{i}", radius=0.0022, depth=l_noz * 0.72, vertices=12, bevel=0.0003,
            location=(nx, ny, -0.010), material=mats["stainless_steel"], collection=collection,
        )
        barrel.parent = rotor
        tip = make_cylinder(
            f"{name}_noz_tip_{i}", radius=0.00075, depth=l_noz * 0.45, vertices=10, bevel=0.00015,
            location=(0.0, 0.0, -0.016), material=mats["gripper_black_anodized"], collection=collection,
        )
        tip.parent = barrel
        nozzles.append(barrel)

    # Integrated head-mounted optical fly-camera + cyan strobe ring
    make_beveled_box(
        f"{name}_flycam", (0.032, 0.028, 0.036), location=(r_rev + 0.018, 0.0, 0.012),
        bevel=0.0015, segments=2, material=mats["anodized_alu_dark"], collection=collection,
    ).parent = root
    make_cylinder(
        f"{name}_cam_ring", radius=0.014, depth=0.004, vertices=20, bevel=0.0004,
        location=(r_rev + 0.018, 0.0, -0.008), material=mats["vision_light_cyan"], collection=collection,
    ).parent = root

    return {"root": root, "rotor": rotor, "active_nozzle": nozzles[0], "nozzles": nozzles}


def build_placement_bank(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    hero_module_idx: int = 4,
    detail: str = "hero",
) -> dict[str, bpy.types.Object]:
    """Build the 12-module SMT high-speed placement bank (exact 1.00 x 2.23 x 1.45 m per module)."""
    col = collection or get_or_create_collection("Stage1_Placement")
    spec = load_spec()
    sub = get_substation("placement_bank")
    pm = spec["machines"]["placement_module"]
    z_work = float(spec["conveyor"]["working_height_m"])

    mL = float(pm["length_m"])    # 1.00 m
    mD = float(pm["depth_m"])     # 2.23 m
    mH = float(pm["height_m"])    # 1.45 m
    n_mods = int(sub["module_count"])
    x0 = float(sub["x_start_m"])
    pitch = (float(sub["x_end_m"]) - x0) / n_mods

    result: dict[str, bpy.types.Object] = {}

    for idx in range(n_mods):
        xm = x0 + (idx + 0.5) * pitch
        is_hero = (idx == hero_module_idx and detail == "hero")
        mod_root = make_empty(f"PlacementMod_{idx:02d}", location=(xm, 0.0, 0.0), collection=col)

        # Heavy vibration-damped machine base (below conveyor)
        make_beveled_box(
            f"Place_{idx:02d}_Base", (mL, mD * 0.98, z_work - 0.06),
            location=(0.0, 0.0, 0.5 * (z_work - 0.06)), bevel=0.008, segments=2,
            material=mats["powder_steel_dark"], collection=col,
        ).parent = mod_root

        # Side gantry columns + top bridge (exact 1.00 x 2.23 x 1.45 m envelope)
        for sy in (-0.45 * mD, 0.45 * mD):
            make_beveled_box(
                f"Place_{idx:02d}_Col_{sy:.1f}", (mL * 0.98, 0.14, mH - z_work + 0.06),
                location=(0.0, sy, z_work - 0.06 + 0.5 * (mH - z_work + 0.06)),
                bevel=0.006, segments=2, material=mats["powder_steel_dark"], collection=col,
            ).parent = mod_root

        make_beveled_box(
            f"Place_{idx:02d}_Roof", (mL, mD, 0.14),
            location=(0.0, 0.0, mH - 0.07), bevel=0.008, segments=2,
            material=mats["powder_steel_dark"], collection=col,
        ).parent = mod_root

        # Front & Rear 8 mm tape feeder banks + component reels (40 front + 40 rear = 80 slots)
        for side_sign, stag in [(-1.0, "F"), (1.0, "R")]:
            feeder_y = side_sign * (0.5 * mD - 0.34)
            make_beveled_box(
                f"Place_{idx:02d}_FeederBank_{stag}", (mL * 0.88, 0.46, 0.14),
                location=(0.0, feeder_y, z_work - 0.03), bevel=0.004, segments=2,
                material=mats["anodized_alu_dark"], collection=col,
            ).parent = mod_root

            if is_hero:
                # Detailed individual 8 mm intelligent tape feeders + 180 mm reels
                for f_i in range(0, 40, 2):
                    fx = -0.39 + f_i * 0.020
                    make_beveled_box(
                        f"Feeder_{stag}_{f_i:02d}", (0.007, 0.42, 0.065),
                        location=(fx, feeder_y, z_work + 0.015), bevel=0.0008, segments=1,
                        material=mats["anodized_alu_silver"] if (f_i % 4 == 0) else mats["anodized_alu_dark"],
                        collection=col,
                    ).parent = mod_root
                    # Component tape reel hanging at outer edge
                    make_cylinder(
                        f"Reel_{stag}_{f_i:02d}", radius=0.088, depth=0.009, vertices=20, bevel=0.0005,
                        location=(fx, side_sign * (0.5 * mD - 0.08), z_work - 0.24),
                        rotation=(0.0, math.pi * 0.5, 0.0),
                        material=mats["powder_steel_light"] if (f_i % 4 == 0) else mats["drag_chain_black"],
                        collection=col,
                    ).parent = mod_root

        # Dual Y-axis linear gantry beams + Revolver Heads inside hero module
        if is_hero:
            gantry_1 = make_empty("Placement_Gantry_1", location=(-0.16, 0.0, z_work + 0.24), parent=mod_root, collection=col)
            make_beveled_box(
                "Gantry1_Beam", (0.11, mD * 0.82, 0.095), location=(0.0, 0.0, 0.08),
                bevel=0.004, segments=2, material=mats["anodized_alu_silver"], collection=col,
            ).parent = gantry_1
            head_1 = build_revolver_head("RevolverHead_1", mats, col, location=(0.0, 0.0, -0.205))
            head_1["root"].parent = gantry_1

            gantry_2 = make_empty("Placement_Gantry_2", location=(0.22, 0.0, z_work + 0.24), parent=mod_root, collection=col)
            make_beveled_box(
                "Gantry2_Beam", (0.11, mD * 0.82, 0.095), location=(0.0, 0.0, 0.08),
                bevel=0.004, segments=2, material=mats["anodized_alu_silver"], collection=col,
            ).parent = gantry_2
            head_2 = build_revolver_head("RevolverHead_2", mats, col, location=(0.0, 0.05, -0.205))
            head_2["root"].parent = gantry_2

            # High-intensity internal machine vision lights for macro motion blur clarity
            add_cell_vision_light("Place_VisionTop", (xm, 0.0, mH - 0.18), energy=55.0, size=0.65, color=(0.76, 0.94, 1.0))
            add_cell_vision_light("Place_VisionSide", (xm - 0.25, -0.45, z_work + 0.25), energy=24.0, size=0.35, color=(0.95, 0.98, 1.0), rotation=(math.radians(65.0), 0.0, 0.0))

            result["hero_module"] = mod_root
            result["gantry_1"] = gantry_1
            result["head_1"] = head_1["root"]
            result["rotor_1"] = head_1["rotor"]
            result["active_nozzle_1"] = head_1["active_nozzle"]
            result["gantry_2"] = gantry_2
            result["head_2"] = head_2["root"]
            result["rotor_2"] = head_2["rotor"]
        else:
            # Closed dark-tinted polycarbonate inspection hood for adjacent modules
            make_beveled_box(
                f"Place_{idx:02d}_Window", (mL * 0.86, mD * 0.72, 0.36),
                location=(0.0, 0.0, z_work + 0.24), bevel=0.005, segments=1,
                material=mats["esd_polycarbonate"], collection=col,
            ).parent = mod_root

        # Stack light every 3rd module
        if idx % 3 == 0:
            make_cylinder(
                f"Place_{idx:02d}_Stack", radius=0.028, depth=0.22, vertices=14, bevel=0.002,
                location=(0.0, -0.45 * mD, mH + 0.11),
                material=mats["stack_green"], collection=col,
            ).parent = mod_root

    return result

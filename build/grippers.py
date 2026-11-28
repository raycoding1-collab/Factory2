"""Precision robotic end-effectors (vacuum manifold, BTB force-compliance finger,
electric torque screwdriver spindle, heated adhesive dispensing valve).
"""
from __future__ import annotations

import math
import bpy
from build.utils import make_beveled_box, make_cylinder, make_empty, make_tube_curve


def build_vacuum_gripper(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    span_x: float = 0.044,
    span_y: float = 0.036,
) -> dict[str, bpy.types.Object]:
    """4-cup ESD silicone vacuum gripper mounted below tool flange (Z=0 at flange, tip at Z=-0.068 m)."""
    root = make_empty(name, collection=collection)

    # Flange adapter collar
    collar = make_cylinder(
        f"{name}_collar",
        radius=0.020,
        depth=0.018,
        vertices=24,
        bevel=0.001,
        location=(0.0, 0.0, -0.009),
        material=mats["gripper_black_anodized"],
        collection=collection,
    )
    collar.parent = root

    # Machined H-frame manifold (central X spine + two Y end-bars directly above all 4 stems!)
    spine = make_beveled_box(
        f"{name}_spine_x",
        (span_x + 0.016, 0.018, 0.012),
        location=(0.0, 0.0, -0.024),
        bevel=0.0015,
        segments=2,
        material=mats["gripper_black_anodized"],
        collection=collection,
    )
    spine.parent = root
    for side_tag, bx in [("L", -0.5 * span_x), ("R", 0.5 * span_x)]:
        bar = make_beveled_box(
            f"{name}_bar_y_{side_tag}",
            (0.016, span_y + 0.016, 0.012),
            location=(bx, 0.0, -0.024),
            bevel=0.0015,
            segments=2,
            material=mats["gripper_black_anodized"],
            collection=collection,
        )
        bar.parent = root

    # 4 spring-loaded vacuum cup stems + compressible silicone cups
    cups = []
    for idx, (cx, cy) in enumerate([
        (-0.5 * span_x, -0.5 * span_y),
        (0.5 * span_x, -0.5 * span_y),
        (-0.5 * span_x, 0.5 * span_y),
        (0.5 * span_x, 0.5 * span_y),
    ]):
        stem = make_cylinder(
            f"{name}_stem_{idx}",
            radius=0.0032,
            depth=0.026,
            vertices=16,
            bevel=0.0004,
            location=(cx, cy, -0.043),
            material=mats["stainless_steel"],
            collection=collection,
        )
        stem.parent = root
        cup = make_cylinder(
            f"{name}_cup_{idx}",
            radius=0.0062,
            depth=0.012,
            vertices=20,
            bevel=0.0008,
            location=(cx, cy, -0.062),
            material=mats["silicone_vacuum_cup"],
            collection=collection,
        )
        cup.parent = root
        cups.append(cup)

    # Integrated downward coaxial vision camera
    cam = make_beveled_box(
        f"{name}_vision_cam",
        (0.022, 0.022, 0.026),
        location=(0.0, 0.030, -0.032),
        bevel=0.0012,
        segments=2,
        material=mats["anodized_alu_dark"],
        collection=collection,
    )
    cam.parent = root
    ring = make_cylinder(
        f"{name}_vision_ring",
        radius=0.012,
        depth=0.004,
        vertices=24,
        bevel=0.0004,
        location=(0.0, 0.030, -0.047),
        material=mats["vision_light_cyan"],
        collection=collection,
    )
    ring.parent = root

    return {"root": root, "cups": cups[0], "all_cups": cups}


def build_btb_press_tool(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Force-controlled (<=10 N) BTB connector buckling tool with load-cell collar & vision camera.
    Mounts on 6-axis flange (+X approach axis): extends from X=0 to tip at X=+0.088 m.
    """
    root = make_empty(name, collection=collection)

    # 6-axis flange mount & 6-DOF force/torque sensor ring (silver metallic band)
    mount = make_cylinder(
        f"{name}_mount",
        radius=0.024,
        depth=0.018,
        vertices=24,
        bevel=0.001,
        location=(0.009, 0.0, 0.0),
        rotation=(0.0, math.pi * 0.5, 0.0),
        material=mats["gripper_black_anodized"],
        collection=collection,
    )
    mount.parent = root

    load_cell = make_cylinder(
        f"{name}_force_sensor",
        radius=0.022,
        depth=0.014,
        vertices=24,
        bevel=0.0008,
        location=(0.025, 0.0, 0.0),
        rotation=(0.0, math.pi * 0.5, 0.0),
        material=mats["anodized_alu_silver"],
        collection=collection,
    )
    load_cell.parent = root

    # Compliant linear guide block + precision non-marring Delrin/anodized press foot
    guide = make_beveled_box(
        f"{name}_compliance_body",
        (0.036, 0.026, 0.026),
        location=(0.050, 0.0, 0.0),
        bevel=0.0015,
        segments=2,
        material=mats["gripper_black_anodized"],
        collection=collection,
    )
    guide.parent = root

    finger = make_beveled_box(
        f"{name}_press_finger",
        (0.020, 0.0042, 0.011),
        location=(0.078, 0.0, 0.0),
        bevel=0.0004,
        segments=2,
        material=mats["stainless_steel"],
        collection=collection,
    )
    finger.parent = root

    # Status LED ring showing active <=10 N force-control lock
    led = make_cylinder(
        f"{name}_force_led",
        radius=0.023,
        depth=0.003,
        vertices=24,
        bevel=0.0003,
        location=(0.034, 0.0, 0.0),
        rotation=(0.0, math.pi * 0.5, 0.0),
        material=mats["vision_light_cyan"],
        collection=collection,
    )
    led.parent = root

    # Side micro-vision alignment camera
    cam = make_beveled_box(
        f"{name}_align_cam",
        (0.028, 0.018, 0.018),
        location=(0.052, 0.024, 0.0),
        bevel=0.001,
        segments=2,
        material=mats["anodized_alu_dark"],
        collection=collection,
    )
    cam.parent = root

    return root


def build_screwdriver_spindle(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> dict[str, bpy.types.Object]:
    """IIoT brushless electric torque screwdriver for M1.2-M1.4 micro-fasteners (Z down)."""
    root = make_empty(name, collection=collection)
    body = make_cylinder(
        f"{name}_motor",
        radius=0.018,
        depth=0.145,
        vertices=24,
        bevel=0.0012,
        location=(0.0, 0.0, 0.095),
        material=mats["anodized_alu_dark"],
        collection=collection,
    )
    body.parent = root

    ring = make_cylinder(
        f"{name}_torque_led",
        radius=0.019,
        depth=0.006,
        vertices=24,
        bevel=0.0005,
        location=(0.0, 0.0, 0.042),
        material=mats["led_pass_green"],
        collection=collection,
    )
    ring.parent = root

    sleeve = make_cylinder(
        f"{name}_vacuum_sleeve",
        radius=0.007,
        depth=0.045,
        vertices=20,
        bevel=0.0005,
        location=(0.0, 0.0, 0.022),
        material=mats["stainless_steel"],
        collection=collection,
    )
    sleeve.parent = root

    bit = make_cylinder(
        f"{name}_bit",
        radius=0.0014,
        depth=0.022,
        vertices=12,
        bevel=0.0002,
        location=(0.0, 0.0, 0.011),
        material=mats["anodized_alu_silver"],
        collection=collection,
    )
    bit.parent = root
    return {"root": root, "bit": bit, "ring": ring}


def build_adhesive_dispenser(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """AI pressure-compensated heated micro-dispensing valve for waterproof back-cover adhesive."""
    root = make_empty(name, collection=collection)
    valve = make_beveled_box(
        f"{name}_valve_body",
        (0.038, 0.032, 0.088),
        location=(0.0, 0.0, 0.068),
        bevel=0.002,
        segments=2,
        material=mats["anodized_alu_dark"],
        collection=collection,
    )
    valve.parent = root

    barrel = make_cylinder(
        f"{name}_syringe_barrel",
        radius=0.012,
        depth=0.095,
        vertices=20,
        bevel=0.001,
        location=(0.022, 0.0, 0.082),
        material=mats["anodized_alu_silver"],
        collection=collection,
    )
    barrel.parent = root

    needle = make_cylinder(
        f"{name}_nozzle",
        radius=0.0012,
        depth=0.024,
        vertices=16,
        bevel=0.0002,
        location=(0.0, 0.0, 0.012),
        material=mats["stainless_steel"],
        collection=collection,
    )
    needle.parent = root

    hose = make_tube_curve(
        f"{name}_air_hose",
        [(0.022, 0.0, 0.13), (0.045, 0.02, 0.17), (0.02, 0.06, 0.24)],
        radius=0.003,
        material=mats["pneumatic_hose_blue"],
        collection=collection,
    )
    hose.parent = root
    return root

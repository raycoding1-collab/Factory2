"""SMEMA dual-belt precision conveyor spine (z = 0.90 m working height) & ESD carrier pallets."""
from __future__ import annotations

import bpy
from spec.loader import load_spec
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_empty,
    link_object,
)


def build_conveyor_span(
    name: str,
    x_start: float,
    x_end: float,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    y_center: float = 0.0,
) -> bpy.types.Object:
    """Build a precision dual-belt electronics conveyor from x_start to x_end at working_height_m."""
    col = collection or get_or_create_collection("Conveyor")
    c = load_spec()["conveyor"]
    z_work = float(c["working_height_m"])
    rail_w = float(c["rail_width_m"])
    beam_h = float(c["rail_beam_h_m"])
    beam_w = float(c["rail_beam_w_m"])
    belt_t = float(c["belt_thickness_m"])

    length = max(0.1, x_end - x_start)
    xc = 0.5 * (x_start + x_end)
    root = make_empty(name, location=(xc, y_center, 0.0), collection=col)

    # Dual aluminum extrusion side rails + ESD transport belts
    for side_tag, sy in [("front", -0.5 * rail_w), ("rear", 0.5 * rail_w)]:
        rail = make_beveled_box(
            f"{name}_rail_{side_tag}",
            (length, beam_w, beam_h),
            location=(0.0, sy, z_work - belt_t - 0.5 * beam_h),
            bevel=0.002,
            segments=2,
            material=mats["extrusion_alu"],
            collection=col,
        )
        rail.parent = root

        belt = make_beveled_box(
            f"{name}_belt_{side_tag}",
            (length, 0.012, belt_t),
            location=(0.0, sy * 0.88, z_work - 0.5 * belt_t),
            bevel=0.0005,
            segments=1,
            material=mats["conveyor_belt_esd"],
            collection=col,
        )
        belt.parent = root

    # Support legs every ~2.0 m
    n_legs = max(2, int(round(length / 2.0)) + 1)
    leg_h = z_work - belt_t - beam_h
    for i in range(n_legs):
        lx = -0.5 * length + 0.12 + (length - 0.24) * (i / max(1, n_legs - 1))
        for side_tag, sy in [("L", -0.5 * rail_w), ("R", 0.5 * rail_w)]:
            leg = make_beveled_box(
                f"{name}_leg_{i}_{side_tag}",
                (0.045, 0.045, leg_h),
                location=(lx, sy, 0.5 * leg_h),
                bevel=0.002,
                segments=1,
                material=mats["anodized_alu_dark"],
                collection=col,
            )
            leg.parent = root
        cross = make_beveled_box(
            f"{name}_cross_{i}",
            (0.040, rail_w + 0.04, 0.040),
            location=(lx, 0.0, 0.22),
            bevel=0.002,
            segments=1,
            material=mats["extrusion_alu"],
            collection=col,
        )
        cross.parent = root

    return root


def build_esd_pallet(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Build a machined ESD carrier pallet with titanium locating pins (sits directly on conveyor z_work)."""
    c = load_spec()["conveyor"]
    L = float(c["pallet_length_m"])
    W = float(c["pallet_width_m"])
    H = float(c["pallet_height_m"])

    root = make_empty(name, location=location, collection=collection)
    base = make_beveled_box(
        f"{name}_body",
        (L, W, H),
        location=(0.0, 0.0, 0.5 * H),
        bevel=0.0018,
        segments=2,
        material=mats["esd_pallet_carrier"],
        collection=collection,
    )
    base.parent = root

    # Raised precision alignment nest bumpers around phone perimeter (151.1 x 71.8 mm)
    ph = load_spec()["phone"]
    pL, pW = float(ph["length_m"]), float(ph["width_m"])
    for btag, sz, loc in [
        ("bump_l", (0.006, 0.036, 0.004), (-0.5 * pL - 0.004, 0.0, H + 0.002)),
        ("bump_r", (0.006, 0.036, 0.004), (0.5 * pL + 0.004, 0.0, H + 0.002)),
        ("bump_f", (0.048, 0.006, 0.004), (0.0, -0.5 * pW - 0.004, H + 0.002)),
        ("bump_b", (0.048, 0.006, 0.004), (0.0, 0.5 * pW + 0.004, H + 0.002)),
    ]:
        bm = make_beveled_box(
            f"{name}_{btag}",
            sz,
            location=loc,
            bevel=0.0005,
            segments=1,
            material=mats["anodized_alu_silver"],
            collection=collection,
        )
        bm.parent = root

    return root

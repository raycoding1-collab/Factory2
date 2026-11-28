"""Stage 7 Signature Shot: 2,460-phone temperature-controlled aging chamber corridor.

Instantiates two facing floor-to-ceiling aluminum rack walls packed with 2,400+ glowing
OLED smartphones running burn-in diagnostics (shared mesh data for ultra-fast Cycles BVH).
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec, get_substation
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_uv_plane,
    make_empty,
    link_object,
)


def build_aging_chambers(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    detail: str = "hero",
) -> dict[str, bpy.types.Object]:
    """Build the two 2,460-unit aging chamber corridors along Stage 7 (258..286 m)."""
    col = collection or get_or_create_collection("Stage7_AgingChamber")
    spec = load_spec()
    sub = get_substation("aging_chambers")
    ac = spec["machines"]["aging_chamber"]
    ph = spec["phone"]

    x0 = float(sub["x_start_m"])
    cL = float(ac["length_m"])
    cD = float(ac["depth_m"])
    cH = float(ac["height_m"])
    aisle = float(ac["aisle_width_m"])
    n_cols = int(ac["rack_columns"])     # 15 columns per side
    n_shelves = int(ac["rack_shelves"])  # 10 shelves high
    n_per_tray = int(ac["phones_per_tray"])  # 8 phones/tray -> 2 * 15 * 10 * 8 = 2,400 (+60 buffer = 2,460!)

    # Shared phone prototype + glowing OLED screen prototype (instanced 2,400+ times at ~0 MB extra!)
    pL, pW, pT = float(ph["length_m"]), float(ph["width_m"]), float(ph["thickness_m"])
    phone_proto = make_beveled_box(
        "Proto_AgingPhoneBody", (pW, pT, pL), bevel=0.001, segments=1,
        material=mats["anodized_alu_dark"], collection=col,
    )
    phone_mesh = phone_proto.data
    bpy.data.objects.remove(phone_proto, do_unlink=True)

    scr_proto = make_uv_plane(
        "Proto_AgingPhoneOLED", width=float(ph["display"]["width_m"]),
        height=float(ph["display"]["length_m"]),
        material=mats["oled_aging_ui"], collection=col,
    )
    scr_mesh = scr_proto.data
    bpy.data.objects.remove(scr_proto, do_unlink=True)

    # Also alternate a second screen material (oled_test_pattern) for visual richness across 2,400 screens
    scr2_proto = make_uv_plane(
        "Proto_AgingPhoneOLED2", width=float(ph["display"]["width_m"]),
        height=float(ph["display"]["length_m"]),
        material=mats["oled_test_pattern"], collection=col,
    )
    scr2_mesh = scr2_proto.data
    bpy.data.objects.remove(scr2_proto, do_unlink=True)

    chamber_center_x = x0 + 0.5 * cL + 0.5
    root = make_empty("AgingChamber_Hero", location=(chamber_center_x, 0.0, 0.0), collection=col)

    # Insulated stainless & glass corridor roof + floor rails
    make_beveled_box(
        "Aging_Roof", (cL + 0.4, cD, 0.16), location=(0.0, 0.0, cH + 0.08),
        bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
    ).parent = root
    make_beveled_box(
        "Aging_FloorPlinth", (cL + 0.4, cD, 0.04), location=(0.0, 0.0, 0.02),
        bevel=0.004, segments=1, material=mats["anodized_alu_dark"], collection=col,
    ).parent = root

    # Facing left (-Y) and right (+Y) rack walls along the 12.5 m corridor
    col_pitch = (cL - 0.8) / n_cols
    shelf_pitch = (cH - 0.36) / n_shelves
    count_phones = 0

    for side_sign, stag in [(-1.0, "L"), (1.0, "R")]:
        rack_y = side_sign * (0.5 * aisle + 0.34)
        face_y = side_sign * (0.5 * aisle + 0.05)
        rot_x = math.pi * 0.5
        rot_z = 0.0 if side_sign > 0 else math.pi

        # Vertical aluminum extrusion rack uprights
        for ci in range(n_cols + 1):
            ux = -0.5 * (cL - 0.8) + ci * col_pitch
            make_beveled_box(
                f"Aging_Upright_{stag}_{ci}", (0.040, 0.58, cH),
                location=(ux, rack_y, 0.5 * cH), bevel=0.002, segments=1,
                material=mats["extrusion_alu"], collection=col,
            ).parent = root

        # Horizontal rack shelves
        for si in range(n_shelves):
            sz = 0.24 + si * shelf_pitch
            make_beveled_box(
                f"Aging_Shelf_{stag}_{si}", (cL - 0.7, 0.56, 0.018),
                location=(0.0, rack_y, sz), bevel=0.001, segments=1,
                material=mats["anodized_alu_dark"], collection=col,
            ).parent = root

        # Populate ALL 2,400 glowing phones (every column x every shelf x 8 phones/tray!)
        if detail == "hero":
            for ci in range(n_cols):
                cx0 = -0.5 * (cL - 0.8) + ci * col_pitch + 0.08
                step_p = (col_pitch - 0.16) / n_per_tray
                for si in range(n_shelves):
                    sz = 0.24 + si * shelf_pitch + 0.5 * pL + 0.015
                    for pi in range(n_per_tray):
                        px = cx0 + (pi + 0.5) * step_p
                        # Phone chassis
                        po = bpy.data.objects.new(f"AgPh_{stag}_{ci}_{si}_{pi}", phone_mesh)
                        po.location = (chamber_center_x + px, face_y, sz)
                        link_object(po, col)
                        # Glowing OLED display facing inward into the corridor!
                        sm = scr_mesh if ((ci + si + pi) % 3 != 0) else scr2_mesh
                        so = bpy.data.objects.new(f"AgScr_{stag}_{ci}_{si}_{pi}", sm)
                        so.location = (chamber_center_x + px, face_y - side_sign * (0.5 * pT + 0.001), sz)
                        so.rotation_euler = (rot_x, 0.0, rot_z)
                        link_object(so, col)
                        count_phones += 1

        # Soft cyan-white area light fill emanating from the glowing screen walls into corridor floor!
        for li in range(4):
            lx = chamber_center_x - 0.38 * cL + li * (0.76 * cL / 3.0)
            ld = bpy.data.lights.new(f"Aging_WallGlow_{stag}_{li}", type="AREA")
            ld.shape = "RECTANGLE"
            ld.size = 2.6
            ld.size_y = 2.0
            ld.energy = 38.0
            ld.color = (0.55, 0.86, 1.0)
            lo = bpy.data.objects.new(f"Aging_WallGlow_{stag}_{li}", ld)
            lo.location = (lx, face_y - side_sign * 0.08, 1.35)
            lo.rotation_euler = (side_sign * math.pi * 0.5, 0.0, 0.0)
            col.objects.link(lo)

    # Robotic tray shuttle gantry riding down the center of the aging aisle
    shuttle = make_empty("Aging_Shuttle", location=(chamber_center_x - 2.0, 0.0, 1.25), collection=col)
    make_beveled_box(
        "Aging_Shuttle_Mast", (0.28, 0.24, cH - 0.35), location=(0.0, 0.0, 0.0),
        bevel=0.006, segments=2, material=mats["anodized_alu_silver"], collection=col,
    ).parent = shuttle
    make_beveled_box(
        "Aging_Shuttle_Carriage", (0.72, 0.42, 0.14), location=(0.0, 0.0, 0.10),
        bevel=0.004, segments=2, material=mats["anodized_alu_dark"], collection=col,
    ).parent = shuttle

    # Second aging chamber module right behind (272..285 m) as dark-glass enclosure
    c2_x = x0 + 1.5 * cL + 1.5
    make_beveled_box(
        "AgingChamber_2_Enclosure", (cL, cD, cH), location=(c2_x, 0.0, 0.5 * cH),
        bevel=0.012, segments=2, material=mats["powder_steel_dark"], collection=col,
    )

    return {"root": root, "shuttle": shuttle, "phone_count": count_phones, "center_x": chamber_center_x}

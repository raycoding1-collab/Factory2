"""Test & Inspection Stations:
  - Stage 2: 40-slot multi-channel drawer board testers (4 drawers x 10 slots/cabinet)
  - Stage 5: 8-slot IP68 air-pressure decay leak test bank + dome-light cosmetic AI AOI
  - Stage 6: 49 in-house final test stations (RF anechoic chambers, camera AF booths,
             display optical booths, audio, power, sensor stations).
"""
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
from build.aoi import build_modular_cell_enclosure


def build_board_testers(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    hero_rack_idx: int = 0,
) -> dict[str, object]:
    """Build Stage 2 40-slot drawer-type multi-channel board testers (4 racks along 64..96 m)."""
    col = collection or get_or_create_collection("Stage2_BoardTest")
    spec = load_spec()
    bt = spec["machines"]["board_tester"]
    w = float(bt["cabinet_width_m"])
    d = float(bt["cabinet_depth_m"])
    h = float(bt["cabinet_height_m"])
    n_drawers = int(bt["drawers_per_cabinet"])
    slots_per = int(bt["slots_per_drawer"])

    drawers_hero = []
    leds_hero = []

    for r_idx in range(4):
        sub = get_substation(f"board_test_rack_{r_idx + 1}")
        x0, x1 = float(sub["x_start_m"]), float(sub["x_end_m"])
        # 2 cabinets per 8 m rack bay, located behind conveyor (+Y = +0.95 m) so robot loads from conveyor
        for c_i, xc in enumerate((x0 + 2.2, x0 + 5.6)):
            is_hero = (r_idx == hero_rack_idx and c_i == 0)
            cab = make_empty(f"BoardTester_R{r_idx}_C{c_i}", location=(xc, 0.95, 0.0), collection=col)

            # Heavy rack cabinet shell (sides, top, back, base; open front for drawers)
            make_beveled_box(
                f"BT_Base_{r_idx}_{c_i}", (w, d, 0.34), location=(0.0, 0.0, 0.17),
                bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
            ).parent = cab
            make_beveled_box(
                f"BT_Top_{r_idx}_{c_i}", (w, d, 0.20), location=(0.0, 0.0, h - 0.10),
                bevel=0.008, segments=2, material=mats["powder_steel_dark"], collection=col,
            ).parent = cab
            for stag, sx in [("L", -0.5 * w + 0.06), ("R", 0.5 * w - 0.06)]:
                make_beveled_box(
                    f"BT_Side_{r_idx}_{c_i}_{stag}", (0.12, d, h), location=(sx, 0.0, 0.5 * h),
                    bevel=0.006, segments=2, material=mats["powder_steel_dark"], collection=col,
                ).parent = cab
            make_beveled_box(
                f"BT_Back_{r_idx}_{c_i}", (w, 0.12, h), location=(0.0, 0.5 * d - 0.06, 0.5 * h),
                bevel=0.006, segments=2, material=mats["powder_steel_dark"], collection=col,
            ).parent = cab

            # 4 stacked 10-board multi-channel test drawers (4 x 10 = 40 boards per tester!)
            for dr in range(n_drawers):
                dz = 0.54 + dr * 0.35
                drawer_root = make_empty(
                    f"BT_Drawer_R{r_idx}_C{c_i}_D{dr}",
                    location=(0.0, -0.5 * d + 0.35, dz),
                    parent=cab,
                    collection=col,
                )
                # Drawer front faceplate + machined aluminum pull handle + tray bed
                make_beveled_box(
                    f"BT_Face_{r_idx}_{c_i}_{dr}", (w - 0.28, 0.032, 0.28),
                    location=(0.0, -0.34, 0.0), bevel=0.004, segments=2,
                    material=mats["anodized_alu_dark"], collection=col,
                ).parent = drawer_root
                make_beveled_box(
                    f"BT_Tray_{r_idx}_{c_i}_{dr}", (w - 0.32, 0.64, 0.024),
                    location=(0.0, -0.02, -0.09), bevel=0.002, segments=1,
                    material=mats["anodized_alu_silver"], collection=col,
                ).parent = drawer_root

                # 10 individual mainboard pogo-pin test nests & status LEDs per drawer
                if is_hero or r_idx == hero_rack_idx:
                    for s_i in range(slots_per):
                        sx = -0.66 + s_i * (1.32 / (slots_per - 1))
                        # Mini PCB inside nest
                        make_beveled_box(
                            f"BT_Board_{r_idx}_{c_i}_{dr}_{s_i}", (0.062, 0.064, 0.003),
                            location=(sx, -0.10, -0.072), bevel=0.0004, segments=1,
                            material=mats["pcb_soldermask"], collection=col,
                        ).parent = drawer_root
                        # Status LED on drawer faceplate
                        led_mat = mats["led_pass_green"] if ((s_i + dr) % 3 != 0) else mats["led_busy_cyan"]
                        led = make_beveled_box(
                            f"BT_LED_{r_idx}_{c_i}_{dr}_{s_i}", (0.022, 0.006, 0.012),
                            location=(sx, -0.358, 0.085), bevel=0.001, segments=1,
                            material=led_mat, collection=col,
                        )
                        led.parent = drawer_root
                        if is_hero:
                            leds_hero.append(led)
                if is_hero:
                    drawers_hero.append(drawer_root)

            if is_hero:
                add_cell_vision_light(f"BT_HeroLight_{c_i}", (xc, 0.15, h - 0.12), energy=48.0, size=1.4, color=(0.74, 0.94, 1.0))

            # Stack light on top of cabinet
            make_cylinder(
                f"BT_Stack_{r_idx}_{c_i}", radius=0.028, depth=0.22, vertices=14, bevel=0.002,
                location=(-0.78, -0.72, h + 0.11), material=mats["stack_green"], collection=col,
            ).parent = cab

    return {"drawers": drawers_hero, "leds": leds_hero}


def build_checks_stage(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
) -> dict[str, bpy.types.Object]:
    """Build Stage 5: 8-slot IP68 air-pressure leak testers + dome-light cosmetic inspection cell."""
    col = collection or get_or_create_collection("Stage5_Checks")
    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])

    # 1. 8-slot IP68 Leak Test Bank (176..188 m)
    lk_sub = get_substation("leak_test_bank")
    xl_c = 0.5 * (float(lk_sub["x_start_m"]) + float(lk_sub["x_end_m"]))
    build_modular_cell_enclosure(
        "IP68_LeakBank", xl_c, mats, col, length_m=5.6, depth_m=1.65, height_m=2.10,
        open_front_window=True, vision_energy=32.0, stack_color="stack_cyan",
    )
    lm = spec["machines"]["leak_tester"]
    leak_lids = []
    for i in range(8):
        lx = xl_c - 2.1 + i * 0.60
        # Sealed aluminum pressure-decay chamber base + pneumatic clamping lid
        make_beveled_box(
            f"LeakChamber_Base_{i}", (float(lm["chamber_w_m"]), float(lm["chamber_d_m"]), 0.08),
            location=(lx, 0.0, z_work - 0.02), bevel=0.004, segments=2,
            material=mats["anodized_alu_silver"], collection=col,
        )
        lid = make_beveled_box(
            f"LeakChamber_Lid_{i}", (float(lm["chamber_w_m"]), float(lm["chamber_d_m"]), 0.06),
            location=(lx, 0.0, z_work + 0.08), bevel=0.004, segments=2,
            material=mats["anodized_alu_dark"], collection=col,
        )
        leak_lids.append(lid)

    # 2. Dome-Light AI Cosmetic Inspection Station (188..198 m)
    dm_sub = get_substation("cosmetic_dome_aoi")
    xd_c = 0.5 * (float(dm_sub["x_start_m"]) + float(dm_sub["x_end_m"]))
    build_modular_cell_enclosure(
        "Cosmetic_DomeAOI", xd_c, mats, col, length_m=2.8, depth_m=1.65, height_m=2.15,
        open_front_window=True, vision_energy=28.0, stack_color="stack_green",
    )

    dome_r = float(spec["machines"]["cosmetic_dome"]["dome_radius_m"])
    dome_root = make_empty("CosmeticDome_root", location=(xd_c, 0.0, z_work + 0.02), collection=col)
    # Multi-tier precision machined LED dome illuminator (outer shell + glowing inner diffuser)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=dome_r, location=(xd_c, 0.0, z_work + 0.04))
    dome_obj = bpy.context.active_object
    dome_obj.name = "Cosmetic_Dome_Shell"
    # Keep upper hemisphere only
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(dome_obj.data)
    del_verts = [v for v in bm.verts if v.co.z < -0.01]
    bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
    # Also punch top camera aperture hole
    top_verts = [v for v in bm.verts if v.co.z > dome_r * 0.90]
    bmesh.ops.delete(bm, geom=top_verts, context="VERTS")
    bm.to_mesh(dome_obj.data)
    bm.free()
    dome_obj.data.materials.append(mats["anodized_alu_dark"])
    # Move into collection cleanly
    for c in list(dome_obj.users_collection):
        c.objects.unlink(dome_obj)
    col.objects.link(dome_obj)

    # Bright uniform dome light inside the hemisphere (classic optical inspection look!)
    ld = bpy.data.lights.new("CosmeticDome_Light", type="AREA")
    ld.shape = "DISK"
    ld.size = dome_r * 1.4
    ld.energy = 62.0
    ld.color = (0.88, 0.96, 1.0)
    lo = bpy.data.objects.new("CosmeticDome_Light", ld)
    lo.location = (xd_c, 0.0, z_work + dome_r * 0.85)
    col.objects.link(lo)

    # High-resolution telecentric machine-vision camera perched above dome apex
    make_cylinder(
        "Cosmetic_TelecentricLens", radius=0.036, depth=0.18, vertices=24, bevel=0.002,
        location=(xd_c, 0.0, z_work + dome_r + 0.10), material=mats["anodized_alu_dark"], collection=col,
    )
    make_beveled_box(
        "Cosmetic_CamBody", (0.085, 0.085, 0.095), location=(xd_c, 0.0, z_work + dome_r + 0.23),
        bevel=0.004, segments=2, material=mats["anodized_alu_silver"], collection=col,
    )

    return {"leak_lids": leak_lids, "dome": dome_obj, "dome_x": xd_c}


def build_final_test_stage(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
    x_focus_m: float = 234.0,
) -> dict[str, object]:
    """Build Stage 6: 49 in-house final test stations (RF chambers, camera AF booths, display booths)."""
    col = collection or get_or_create_collection("Stage6_FinalTest")
    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])

    # Hero cluster centered around x = 230..242 m so Shot 8 showcases:
    #   1) Pneumatic shielded RF anechoic chamber door closing
    #   2) Illuminated ISO camera AF & color calibration booth
    #   3) Display brightness & colorimetry booth with glowing OLED test pattern
    rf_door = None
    out: dict[str, object] = {}

    # Hero RF Chamber (x = 232.0)
    rf_x = 232.2
    build_modular_cell_enclosure(
        "FinalTest_RF", rf_x, mats, col, length_m=2.2, depth_m=1.65, height_m=2.12,
        open_front_window=True, vision_energy=26.0, stack_color="stack_cyan",
    )
    rf_spec = spec["machines"]["rf_chamber"]
    rw, rd, rh = float(rf_spec["width_m"]), float(rf_spec["depth_m"]), float(rf_spec["height_m"])
    rf_box = make_empty("RF_ShieldBox", location=(rf_x, 0.08, z_work - 0.04), collection=col)
    make_beveled_box(
        "RF_Body", (rw, rd, rh), location=(0.0, 0.0, 0.5 * rh), bevel=0.008, segments=2,
        material=mats["anodized_alu_silver"], collection=col,
    ).parent = rf_box
    # Pneumatic sliding RF-shielded copper-gasket front door
    rf_door = make_beveled_box(
        "RF_PneumaticDoor", (rw - 0.06, 0.036, rh * 0.72),
        location=(rf_x, 0.08 - 0.5 * rd - 0.02, z_work - 0.04 + 0.52 * rh),
        bevel=0.004, segments=2, material=mats["anodized_alu_dark"], collection=col,
    )
    out["rf_door"] = rf_door
    out["rf_x"] = rf_x

    # Hero Camera AF/OIS Calibration Booth (x = 234.4)
    cam_x = 234.4
    build_modular_cell_enclosure(
        "FinalTest_CameraAF", cam_x, mats, col, length_m=2.2, depth_m=1.65, height_m=2.12,
        open_front_window=True, vision_energy=44.0, stack_color="stack_green",
    )
    # Illuminated ISO resolution & color checker lightbox facing the phone camera!
    make_beveled_box(
        "AF_ChartLightbox", (0.86, 0.08, 0.64), location=(cam_x, 0.42, z_work + 0.42),
        bevel=0.006, segments=2, material=mats["anodized_alu_dark"], collection=col,
    )
    make_uv_plane(
        "AF_ChartPanel", 0.80, 0.58, location=(cam_x, 0.376, z_work + 0.42),
        rotation=(math.pi * 0.5, 0.0, 0.0), material=mats["camera_af_chart"], collection=col,
    )
    out["cam_x"] = cam_x

    # Hero Display Colorimetry Optical Booth (x = 236.6)
    disp_x = 236.6
    build_modular_cell_enclosure(
        "FinalTest_Display", disp_x, mats, col, length_m=2.2, depth_m=1.65, height_m=2.12,
        open_front_window=True, vision_energy=22.0, stack_color="stack_green",
    )
    # Optical spectrophotometer head looking down at phone OLED screen
    make_cylinder(
        "Display_SpectroLens", radius=0.038, depth=0.22, vertices=22, bevel=0.002,
        location=(disp_x, 0.0, z_work + 0.36), material=mats["anodized_alu_dark"], collection=col,
    )
    out["disp_x"] = disp_x

    # Surrounding modular final-test stations filling 198..258 m (49 stations total across bank)
    x = 200.0
    idx = 0
    while x <= 256.0:
        if not (230.8 <= x <= 238.0):
            build_modular_cell_enclosure(
                f"FinalTest_Mod_{idx:02d}", x, mats, col, length_m=2.3, depth_m=1.65, height_m=2.12,
                open_front_window=False, vision_energy=0.0, stack_color="stack_green" if idx % 2 == 0 else "stack_cyan",
            )
            idx += 1
        x += 2.6

    return out

"""Procedural unbranded 6.3-inch flagship smartphone (exact 151.1 x 71.8 x 8.06 mm).

Original industrial design with ZERO third-party logos or copied camera layouts:
  - CNC-beveled anodized aluminum midframe (hollowed internal bay for assembly shots)
  - Flat 6.3-inch flexible AMOLED display (95.3% screen-to-body ratio, optional lit test/aging UI)
  - Lithium-polymer battery with white pull-tabs
  - Depaneled mainboard, bending Kapton FPCs, 0.35 mm pitch BTB connectors, M1.3 screws
  - EMI foam gaskets, stainless stiffening plate, continuous waterproof perimeter adhesive bead
  - Glass back cover with original unbranded horizontal 3-lens pill visor camera island
  - Unbranded 180 x 90 x 45 mm retail box
"""
from __future__ import annotations

import math
import bpy
import bmesh
from spec.loader import load_spec
from build.utils import (
    make_beveled_box,
    make_rounded_plate,
    make_cylinder,
    make_tube_curve,
    make_uv_plane,
    make_empty,
    link_object,
    set_material,
    shade_auto_smooth,
)
from build.pcb import build_mainboard


def _make_hollow_midframe(
    name: str,
    L: float,
    W: float,
    H: float,
    wall: float,
    corner_r: float,
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a CNC-milled anodized aluminum perimeter midframe with internal floor web."""
    # Outer perimeter ring built cleanly as outer rounded loop - inner rounded loop + web floor
    outer = make_rounded_plate(
        f"{name}_outer_tmp",
        L,
        W,
        H,
        corner_r,
        bevel_z=0.00045,
        corner_segs=10,
        location=(0.0, 0.0, 0.0),
        material=mat,
        collection=collection,
        center_z=False,
    )
    # Use a boolean difference for the recessed internal assembly cavity (exact wall thickness)
    cavity = make_rounded_plate(
        f"{name}_cav_tmp",
        L - 2.0 * wall,
        W - 2.0 * wall,
        H - 0.0008,  # leave 0.8 mm structural midplane floor above display
        max(0.002, corner_r - wall),
        bevel_z=0.0002,
        corner_segs=8,
        location=(0.0, 0.0, 0.0010),
        material=mat,
        collection=collection,
        center_z=False,
    )
    mod = outer.modifiers.new("Cavity", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cavity
    mod.solver = "EXACT"

    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = outer.evaluated_get(deps)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh.name = name
    shade_auto_smooth(mesh, smooth=True)

    # Clean up temporary boolean meshes
    bpy.data.objects.remove(outer, do_unlink=True)
    bpy.data.objects.remove(cavity, do_unlink=True)

    final_obj = bpy.data.objects.new(name, mesh)
    set_material(final_obj, mat)
    link_object(final_obj, collection)
    return final_obj


def build_back_glass(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Build the flat glass back cover + original unbranded horizontal 3-lens camera visor."""
    ph = load_spec()["phone"]
    L = float(ph["length_m"])
    W = float(ph["width_m"])
    bg = ph["back_glass"]
    t_glass = float(bg["thickness_m"])
    cr = float(ph["corner_radius_m"])
    ci = bg["camera_island"]

    root = make_empty(name, location=location, collection=collection)

    # Flat rear glass plate (sits from z=0 to z=t_glass in local back_glass frame)
    plate = make_rounded_plate(
        f"{name}_glass",
        L - 0.0006,
        W - 0.0006,
        t_glass,
        cr - 0.0003,
        bevel_z=0.00025,
        corner_segs=10,
        location=(0.0, 0.0, 0.0),
        material=mats["phone_back_glass"],
        collection=collection,
        center_z=False,
    )
    plate.parent = root

    # Original unbranded horizontal pill visor near top (+X) end of phone
    ix = 0.5 * L - float(ci["offset_from_top_m"]) - 0.5 * float(ci["height_m"])
    protr = float(ci["protrusion_m"])
    visor = make_rounded_plate(
        f"{name}_camera_visor",
        float(ci["height_m"]),
        float(ci["width_m"]),
        protr,
        float(ci["corner_radius_m"]),
        bevel_z=0.0004,
        corner_segs=8,
        location=(ix, 0.0, t_glass),
        material=mats["anodized_alu_dark"],
        collection=collection,
        center_z=False,
    )
    visor.parent = root

    # 3 recessed optical lenses along Y across the horizontal visor
    n_lens = int(ci["lens_count"])
    r_outer = float(ci["lens_outer_r_m"])
    spacing = float(ci["lens_spacing_m"])
    for k in range(n_lens):
        ly = (k - 0.5 * (n_lens - 1)) * spacing
        ring = make_cylinder(
            f"{name}_lens_ring_{k}",
            radius=r_outer,
            depth=0.0008,
            vertices=28,
            bevel=0.00018,
            location=(ix, ly, t_glass + protr),
            material=mats["phone_frame_alu"],
            collection=collection,
            center_z=False,
        )
        ring.parent = root
        glass = make_cylinder(
            f"{name}_lens_optic_{k}",
            radius=r_outer * 0.78,
            depth=0.0004,
            vertices=24,
            bevel=0.00008,
            location=(ix, ly, t_glass + protr + 0.00045),
            material=mats["camera_lens_glass"],
            collection=collection,
            center_z=False,
        )
        glass.parent = root

    return root


def build_phone_assembly(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    include_mainboard: bool = True,
    include_battery: bool = True,
    include_fpc_btb: bool = True,
    include_screws: bool = True,
    include_reinforcement: bool = True,
    include_adhesive: bool = True,
    include_back_glass: bool = True,
    screen_mode: str = "off",   # "off" | "test_pattern" | "aging_ui"
    detail: str = "hero",
) -> dict[str, bpy.types.Object]:
    """Build modular flagship smartphone returning dict of named sub-assemblies for robotic handoff.

    Exact envelope when fully assembled (bottom display glass z=0.0 to top back glass z=0.00806):
      Length (X): 0.1511 m (151.1 mm)
      Width  (Y): 0.0718 m (71.8 mm)
      Body Z:     0.00806 m (8.06 mm)
    """
    ph = load_spec()["phone"]
    L = float(ph["length_m"])
    W = float(ph["width_m"])
    T_total = float(ph["thickness_m"])
    cr = float(ph["corner_radius_m"])
    wall = float(ph["frame_wall_m"])
    disp = ph["display"]
    t_disp = float(disp["thickness_m"])
    t_back = float(ph["back_glass"]["thickness_m"])
    t_frame = T_total - t_disp - t_back  # exact 6.00 mm midframe between display & back glass

    parts: dict[str, bpy.types.Object] = {}
    root = make_empty(name, location=location, collection=collection)
    parts["root"] = root

    # 1. Flat 6.3-inch flexible AMOLED display (z = 0.0 .. t_disp)
    disp_plate = make_rounded_plate(
        f"{name}_display_glass",
        L - 0.0004,
        W - 0.0004,
        t_disp,
        cr - 0.0002,
        bevel_z=0.0002,
        corner_segs=10,
        location=(0.0, 0.0, 0.0),
        material=mats["oled_off"],
        collection=collection,
        center_z=False,
    )
    disp_plate.parent = root
    parts["display"] = disp_plate

    # Active OLED emissive emitter plane on bottom face (-Z) or top if flipped
    if screen_mode in ("test_pattern", "aging_ui"):
        smat = mats["oled_test_pattern"] if screen_mode == "test_pattern" else mats["oled_aging_ui"]
        oled_plane = make_uv_plane(
            f"{name}_oled_active",
            width=float(disp["width_m"]),
            height=float(disp["length_m"]),
            location=(0.0, 0.0, -0.00005),
            rotation=(math.pi, 0.0, -math.pi * 0.5),
            material=smat,
            collection=collection,
        )
        oled_plane.parent = root
        parts["oled_active"] = oled_plane

    # 2. CNC Anodized Aluminum Midframe (z = t_disp .. t_disp + t_frame)
    if detail == "hero":
        frame = _make_hollow_midframe(
            f"{name}_midframe",
            L,
            W,
            t_frame,
            wall,
            cr,
            mats["phone_frame_alu"],
            collection,
        )
        frame.location = (0.0, 0.0, t_disp)
    else:
        frame = make_rounded_plate(
            f"{name}_midframe",
            L,
            W,
            t_frame,
            cr,
            bevel_z=0.0004,
            corner_segs=6,
            location=(0.0, 0.0, t_disp),
            material=mats["phone_frame_alu"],
            collection=collection,
            center_z=False,
        )
    frame.parent = root
    parts["midframe"] = frame

    # Side power & volume tactile buttons (anodized aluminum)
    if detail == "hero":
        for bname, bx, bl in [("vol_btn", 0.022, 0.024), ("pwr_btn", -0.006, 0.012)]:
            btn = make_beveled_box(
                f"{name}_{bname}",
                (bl, 0.0014, 0.0024),
                location=(bx, 0.5 * W + 0.0003, t_disp + 0.5 * t_frame),
                bevel=0.0003,
                segments=2,
                material=mats["anodized_alu_silver"],
                collection=collection,
            )
            btn.parent = root

    z_bay = t_disp + 0.00105  # Internal seating floor inside hollow midframe

    # 3. Battery pack with pull-tabs (lower half -X of phone)
    if include_battery and detail == "hero":
        bat = ph["battery"]
        bat_obj = make_beveled_box(
            f"{name}_battery",
            (float(bat["length_m"]), float(bat["width_m"]), float(bat["thickness_m"])),
            location=(-0.024, 0.0, z_bay + 0.5 * float(bat["thickness_m"])),
            bevel=0.0005,
            segments=2,
            material=mats["battery_pack"],
            collection=collection,
        )
        bat_obj.parent = root
        parts["battery"] = bat_obj

        # White battery removal pull tabs
        for t_idx, ty in enumerate((-0.016, 0.016)):
            tab = make_beveled_box(
                f"{name}_pulltab_{t_idx}",
                (float(bat["pull_tab_length_m"]), float(bat["pull_tab_width_m"]), 0.00025),
                location=(-0.062, ty, z_bay + float(bat["thickness_m"]) + 0.00012),
                bevel=0.00005,
                segments=1,
                material=mats["battery_pull_tab"],
                collection=collection,
            )
            tab.parent = root

    # 4. Flagship Mainboard (upper half +X of phone)
    if include_mainboard and detail == "hero":
        mb = build_mainboard(
            f"{name}_mainboard",
            mats,
            collection,
            location=(0.036, 0.0, z_bay),
            populated=True,
            solder_reflowed=True,
            with_shields=True,
            detail="hero",
        )
        mb.parent = root
        parts["mainboard"] = mb

    # 5. Bending Kapton FPC ribbon + 0.35 mm pitch BTB connector plug
    if include_fpc_btb and detail == "hero":
        c_spec = ph["connectors"]
        fpc_pts = [
            (0.014, 0.008, z_bay + 0.0038),
            (0.024, 0.008, z_bay + 0.0044),
            (0.042, 0.008, z_bay + 0.0036),
            (0.056, 0.008, z_bay + 0.0018),
        ]
        fpc = make_tube_curve(
            f"{name}_fpc_ribbon",
            fpc_pts,
            radius=0.0012,
            material=mats["fpc_kapton"],
            collection=collection,
        )
        fpc.scale = (1.0, 2.8, 0.22)
        fpc.parent = root
        parts["fpc"] = fpc

        btb_plug = make_beveled_box(
            f"{name}_btb_plug",
            (float(c_spec["btb_width_m"]), float(c_spec["btb_length_m"]), float(c_spec["btb_height_m"])),
            location=(0.057, 0.008, z_bay + 0.0016),
            bevel=0.00012,
            segments=2,
            material=mats["btb_housing"],
            collection=collection,
        )
        btb_plug.parent = root
        parts["btb_plug"] = btb_plug

    # 6. Reinforcement (steel plate, EMI foam, shock pads)
    if include_reinforcement and detail == "hero":
        rf = ph["reinforcement"]
        sp_sz = tuple(float(v) for v in rf["steel_plate_m"])
        splate = make_beveled_box(
            f"{name}_steel_plate",
            sp_sz,
            location=(0.036, 0.0, z_bay + 0.0028),
            bevel=0.00008,
            segments=1,
            material=mats["stainless_steel"],
            collection=collection,
        )
        splate.parent = root
        parts["steel_plate"] = splate

        fm_sz = tuple(float(v) for v in rf["foam_pad_m"])
        for f_idx, (fx, fy) in enumerate([(0.052, -0.020), (-0.010, 0.025)]):
            foam = make_beveled_box(
                f"{name}_foam_{f_idx}",
                fm_sz,
                location=(fx, fy, z_bay + 0.0034),
                bevel=0.00015,
                segments=1,
                material=mats["foam_gasket"],
                collection=collection,
            )
            foam.parent = root

    # 7. M1.3 micro-screws
    if include_screws and detail == "hero":
        f_spec = ph["fasteners"]
        hd_r = 0.5 * float(f_spec["screw_head_d_m"])
        screw_coords = [
            (0.064, 0.026), (0.064, -0.026), (0.014, 0.028), (0.014, -0.028),
            (-0.024, 0.029), (-0.024, -0.029), (-0.064, 0.024), (-0.064, -0.024),
        ]
        screw_objs = []
        for s_idx, (sx, sy) in enumerate(screw_coords):
            scr = make_cylinder(
                f"{name}_screw_{s_idx}",
                radius=hd_r,
                depth=0.0008,
                vertices=16,
                bevel=0.00012,
                location=(sx, sy, z_bay + 0.0032),
                material=mats["stainless_steel"],
                collection=collection,
                center_z=False,
            )
            scr.parent = root
            screw_objs.append(scr)
        parts["screws"] = screw_objs[0]

    # 8. Continuous waterproof perimeter adhesive bead on midframe lip
    if include_adhesive and detail == "hero":
        hx = 0.5 * L - 0.0009
        hy = 0.5 * W - 0.0009
        z_adh = t_disp + t_frame - 0.00015
        adh_pts = [
            (-hx + 0.010, -hy, z_adh), (hx - 0.010, -hy, z_adh),
            (hx, -hy + 0.010, z_adh), (hx, hy - 0.010, z_adh),
            (hx - 0.010, hy, z_adh), (-hx + 0.010, hy, z_adh),
            (-hx, hy - 0.010, z_adh), (-hx, -hy + 0.010, z_adh),
            (-hx + 0.010, -hy, z_adh),
        ]
        adh = make_tube_curve(
            f"{name}_adhesive_bead",
            adh_pts,
            radius=0.00042,
            material=mats["adhesive_bead"],
            collection=collection,
            resolution=12,
        )
        adh.parent = root
        parts["adhesive"] = adh

    # 9. Glass Back Cover (z = t_disp + t_frame = 0.00720 .. 0.00806 m)
    if include_back_glass:
        bg_obj = build_back_glass(
            f"{name}_back_glass",
            mats,
            collection,
            location=(0.0, 0.0, t_disp + t_frame),
        )
        bg_obj.parent = root
        parts["back_glass"] = bg_obj

    return parts


def build_retail_box(
    name: str,
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Build an unbranded flagship smartphone retail box (180 x 90 x 45 mm)."""
    bx = load_spec()["phone"]["retail_box"]
    L, W, H = float(bx["length_m"]), float(bx["width_m"]), float(bx["height_m"])
    root = make_empty(name, location=location, collection=collection)
    base = make_beveled_box(
        f"{name}_base",
        (L, W, H * 0.96),
        location=(0.0, 0.0, 0.48 * H),
        bevel=0.0012,
        segments=2,
        material=mats["retail_box"],
        collection=collection,
    )
    base.parent = root
    lid = make_beveled_box(
        f"{name}_lid",
        (L + 0.0012, W + 0.0012, H * 0.65),
        location=(0.0, 0.0, H - 0.325 * H),
        bevel=0.0014,
        segments=2,
        material=mats["retail_box"],
        collection=collection,
    )
    lid.parent = root
    return root

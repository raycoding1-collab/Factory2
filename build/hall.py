"""Cleanroom factory hall (336 m long, 11 parallel lines on 12 m bays, HEPA ceiling, cable trays)."""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from build.utils import (
    get_or_create_collection,
    make_beveled_box,
    make_cylinder,
    make_empty,
    link_object,
)


def build_hall(
    mats: dict[str, bpy.types.Material],
    x_focus_m: float = 150.0,
    detail_span_m: float = 95.0,
    include_neighbor_lines: bool = True,
) -> bpy.types.Collection:
    """Build the cleanroom hall architecture + receding parallel production lines (LOD instanced)."""
    spec = load_spec()
    h = spec["factory"]["hall"]
    bay_w = float(h["bay_width_m"])
    ceil_z = float(h["ceiling_height_m"])
    x_start = float(h["x_start_m"])
    x_end = float(h["x_end_m"])
    hall_len = x_end - x_start
    n_lines = int(spec["factory"]["parallel_lines_count"])
    hero_idx = int(spec["factory"]["hero_line_index"])
    total_w = n_lines * bay_w
    y_center = (0.5 * (n_lines - 1) - hero_idx) * bay_w

    col = get_or_create_collection("Hall")

    # 1. ESD Epoxy Cleanroom Floor
    make_beveled_box(
        "Hall_Floor",
        (hall_len, total_w + 16.0, 0.20),
        location=(0.5 * (x_start + x_end), y_center, -0.10),
        bevel=0.0,
        segments=0,
        material=mats["esd_epoxy_floor"],
        collection=col,
    )

    # 2. Cleanroom HEPA Plenum Ceiling Slab + Recessed Grid Strips
    make_beveled_box(
        "Hall_Ceiling",
        (hall_len, total_w + 16.0, 0.25),
        location=(0.5 * (x_start + x_end), y_center, ceil_z + 0.125),
        bevel=0.0,
        segments=0,
        material=mats["ceiling_hepa"],
        collection=col,
    )

    # Back & End Cleanroom Enclosure Walls (keep hall light-tight in lights-out mode)
    for wname, sz, loc in [
        ("Wall_West", (0.4, total_w + 16.0, ceil_z), (x_start, y_center, 0.5 * ceil_z)),
        ("Wall_East", (0.4, total_w + 16.0, ceil_z), (x_end, y_center, 0.5 * ceil_z)),
        ("Wall_South", (hall_len, 0.4, ceil_z), (0.5 * (x_start + x_end), y_center - 0.5 * total_w - 8.0, 0.5 * ceil_z)),
        ("Wall_North", (hall_len, 0.4, ceil_z), (0.5 * (x_start + x_end), y_center + 0.5 * total_w + 8.0, 0.5 * ceil_z)),
    ]:
        make_beveled_box(wname, sz, location=loc, bevel=0.0, segments=0, material=mats["powder_steel_dark"], collection=col)

    # 3. Floor AGV lane & safety markings along hero line and adjacent aisles
    agv_y = float(h["agv_lane_offset_y_m"])
    agv_w = float(h["agv_lane_width_m"])
    for line_offset in (-2, -1, 0, 1, 2):
        ly = line_offset * bay_w
        # Two crisp cyan AGV guide strips per aisle
        for dy in (-0.5 * agv_w, 0.5 * agv_w):
            make_beveled_box(
                f"Floor_AGV_Stripe_{line_offset}_{dy:.1f}",
                (312.0, 0.045, 0.002),
                location=(155.0, ly + agv_y + dy, 0.001),
                bevel=0.0,
                segments=0,
                material=mats["floor_line_cyan"],
                collection=col,
            )
        # Subtle amber safety perimeter line along machine front
        make_beveled_box(
            f"Floor_Safety_Amber_{line_offset}",
            (312.0, 0.055, 0.002),
            location=(155.0, ly + 1.45, 0.001),
            bevel=0.0,
            segments=0,
            material=mats["floor_line_amber"],
            collection=col,
        )

    # 4. Structural Columns, Overhead Cable Trays, and Return Air Ducts (shared mesh data!)
    col_sz = float(h["column_size_m"])
    col_pitch = float(h["column_pitch_x_m"])
    col_proto = make_beveled_box(
        "Proto_Column",
        (col_sz, col_sz, ceil_z),
        location=(0.0, 0.0, 0.5 * ceil_z),
        bevel=0.012,
        segments=2,
        material=mats["powder_steel_dark"],
        collection=col,
    )
    col_mesh = col_proto.data
    bpy.data.objects.remove(col_proto, do_unlink=True)

    x_min = max(x_start + 6.0, x_focus_m - detail_span_m)
    x_max = min(x_end - 6.0, x_focus_m + detail_span_m)
    # Place columns across visible X range and visible bay rows
    x = math.floor(x_min / col_pitch) * col_pitch
    c_idx = 0
    while x <= x_max:
        for bay_i in range(-3, 4):
            cy = bay_i * bay_w + 0.5 * bay_w
            co = bpy.data.objects.new(f"Hall_Col_{c_idx}", col_mesh)
            co.location = (x, cy, 0.5 * ceil_z)
            link_object(co, col)
            c_idx += 1
        x += col_pitch

    # Overhead Cable Trays & HVAC Ducting above hero & neighbor lines
    tray_z = float(h["overhead_tray_z_m"])
    duct_z = float(h["duct_z_m"])
    for bay_i in range(-2, 3):
        ly = bay_i * bay_w
        make_beveled_box(
            f"CableTray_{bay_i}",
            (316.0, 0.55, 0.08),
            location=(155.0, ly - 0.65, tray_z),
            bevel=0.005,
            segments=1,
            material=mats["extrusion_alu"],
            collection=col,
        )
        make_cylinder(
            f"HVAC_Duct_{bay_i}",
            radius=0.28,
            depth=316.0,
            vertices=16,
            bevel=0.0,
            location=(155.0, ly + 0.95, duct_z),
            rotation=(0.0, math.pi * 0.5, 0.0),
            material=mats["anodized_alu_silver"],
            collection=col,
        )

    # 5. Neighboring Parallel Production Lines (LOD Instancing for 11-line dark factory depth!)
    if include_neighbor_lines:
        _build_neighbor_lines_lod(col, mats, spec, x_focus_m, detail_span_m)

    return col


def _build_neighbor_lines_lod(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    spec: dict,
    x_focus_m: float,
    span_m: float,
) -> None:
    """Instantiate realistic LOD machine enclosures + glowing stack lights & vision windows on lines 0..10."""
    bay_w = float(spec["factory"]["hall"]["bay_width_m"])
    n_lines = int(spec["factory"]["parallel_lines_count"])
    hero_idx = int(spec["factory"]["hero_line_index"])

    # Shared LOD machine cell prototype meshes
    body_proto = make_beveled_box(
        "Proto_LOD_CellBody", (2.1, 1.65, 2.05), bevel=0.015, segments=1,
        material=mats["powder_steel_dark"], collection=col,
    )
    body_mesh = body_proto.data
    bpy.data.objects.remove(body_proto, do_unlink=True)

    win_proto = make_beveled_box(
        "Proto_LOD_VisionGlow", (1.65, 1.68, 0.72), bevel=0.0, segments=0,
        material=mats["lod_vision_window"], collection=col,
    )
    win_mesh = win_proto.data
    bpy.data.objects.remove(win_proto, do_unlink=True)

    stack_g_proto = make_cylinder(
        "Proto_LOD_StackGreen", radius=0.032, depth=0.14, vertices=10, bevel=0.0,
        material=mats["stack_green"], collection=col,
    )
    stack_g_mesh = stack_g_proto.data
    bpy.data.objects.remove(stack_g_proto, do_unlink=True)

    stack_a_proto = make_cylinder(
        "Proto_LOD_StackAmber", radius=0.032, depth=0.14, vertices=10, bevel=0.0,
        material=mats["stack_amber"], collection=col,
    )
    stack_a_mesh = stack_a_proto.data
    bpy.data.objects.remove(stack_a_proto, do_unlink=True)

    x0 = max(2.0, x_focus_m - span_m)
    x1 = min(308.0, x_focus_m + span_m)

    for line_i in range(n_lines):
        if line_i == hero_idx:
            continue
        ly = (line_i - hero_idx) * bay_w
        # Keep adjacent 6 lines detailed along span; far lines sparse for speed
        step = 3.2 if abs(line_i - hero_idx) <= 3 else 6.4
        x = x0
        idx = 0
        while x <= x1:
            cell = bpy.data.objects.new(f"Line{line_i:02d}_Cell_{idx}", body_mesh)
            cell.location = (x, ly, 1.025)
            link_object(cell, col)

            # Every second cell shows cool internal vision light glow through front window
            if (idx + line_i) % 2 == 0:
                gl = bpy.data.objects.new(f"Line{line_i:02d}_Glow_{idx}", win_mesh)
                gl.location = (x, ly, 1.32)
                gl.scale = (1.0, 1.0, 0.85)
                link_object(gl, col)

            # Stack light beacon on top (mostly green, occasional amber for realism)
            sm = stack_a_mesh if ((idx * 7 + line_i * 3) % 11 == 0) else stack_g_mesh
            st = bpy.data.objects.new(f"Line{line_i:02d}_Stack_{idx}", sm)
            st.location = (x - 0.85, ly + 0.72, 2.28)
            link_object(st, col)

            x += step
            idx += 1

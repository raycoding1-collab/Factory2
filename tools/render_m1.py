"""Milestone 1: Build & verify exact real-world dimensions in Blender (scale-test frame + graybox wide)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
from mathutils import Vector
from spec.loader import load_spec
from build.utils import reset_scene, get_or_create_collection, make_beveled_box, make_cylinder
from build.materials import build_material_library
from build.lighting import configure_render_engine, setup_world_and_hall_lighting, add_cell_vision_light
from build.compositor import setup_compositor
from build.phone import build_phone_assembly
from build.placement import build_placement_bank
from build.robots.six_axis import SixAxisRobotRig
from build.line_assembly import build_full_line


def world_bbox(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    """Compute exact evaluated world-space min/max bounding box across mesh objects."""
    deps = bpy.context.evaluated_depsgraph_get()
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        if obj.type != "MESH":
            continue
        eo = obj.evaluated_get(deps)
        for corner in eo.bound_box:
            wc = eo.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def render_scale_test_and_verify() -> dict:
    """Build exact 1.000 m and 151.1 mm calibration rulers beside the phone, measure & render."""
    spec = load_spec()
    scene = reset_scene()
    mats = build_material_library()
    configure_render_engine(scene, profile_name="draft", lighting_mode="lit")
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 24
    setup_world_and_hall_lighting(scene, x_focus_m=0.0, lighting_mode="lit", span_m=10.0)
    setup_compositor(scene)

    col = get_or_create_collection("ScaleTest")
    # Dark metrology granite surface plate at z = 0
    make_beveled_box("Metrology_Plate", (1.40, 0.70, 0.04), location=(0.0, 0.0, -0.02),
                     bevel=0.003, segments=2, material=mats["powder_steel_dark"], collection=col)

    # 1. Exact 1.000 m reference calibration bar (with 10 cm tick marks)
    make_beveled_box("Ruler_1m_Bar", (1.000, 0.024, 0.008), location=(0.0, 0.14, 0.004),
                     bevel=0.0005, segments=1, material=mats["ruler_white"], collection=col)
    for k in range(11):
        rx = -0.500 + k * 0.100
        make_beveled_box(f"Ruler_1m_Tick_{k}", (0.003, 0.026, 0.0095), location=(rx, 0.14, 0.0048),
                         bevel=0.0, segments=0, material=mats["ruler_tick"], collection=col)

    # 2. Exact 151.1 mm smartphone reference caliper bar right beside the phone
    L_ph = float(spec["phone"]["length_m"])
    W_ph = float(spec["phone"]["width_m"])
    make_beveled_box("Ruler_151_1mm_Bar", (L_ph, 0.012, 0.00806), location=(0.0, -0.068, 0.00403),
                     bevel=0.0002, segments=1, material=mats["ruler_tick"], collection=col)
    # 71.8 mm width caliper bar along Y
    make_beveled_box("Ruler_71_8mm_Bar", (0.012, W_ph, 0.00806), location=(0.5 * L_ph + 0.022, 0.0, 0.00403),
                     bevel=0.0002, segments=1, material=mats["ruler_white"], collection=col)

    # 3. Hero unbranded phone at origin (z=0 bottom display to z=8.06 mm back glass top)
    phone_parts = build_phone_assembly("HeroPhone", mats, col, location=(0.0, 0.0, 0.0), detail="hero")

    # Measure phone body envelope (display + midframe + back glass flat plate, excluding protruding lens visor)
    body_meshes = [
        phone_parts["display"],
        phone_parts["midframe"],
        bpy.data.objects["HeroPhone_back_glass_glass"],
    ]
    pmin, pmax = world_bbox(body_meshes)
    phone_dims = [round(pmax.x - pmin.x, 6), round(pmax.y - pmin.y, 6), round(pmax.z - pmin.z, 6)]

    # Measure 6-axis robot base off to the side
    r6 = SixAxisRobotRig("ScaleCheck_6Axis", mats, col, location=(-0.38, -0.02, 0.0))
    bmin, bmax = world_bbox([bpy.data.objects["ScaleCheck_6Axis_base"]])
    base_dims = [round(bmax.x - bmin.x, 6), round(bmax.y - bmin.y, 6)]

    # Overhead metrology lights + angled 50 mm camera showing 1 m bar, 151.1 mm bar, phone, and 6-axis base
    add_cell_vision_light("ScaleKey", (0.0, -0.3, 1.1), energy=95.0, size=1.2, color=(0.95, 0.98, 1.0))
    cam_data = bpy.data.cameras.new("ScaleCam")
    cam_data.sensor_width = 36.0
    cam_data.lens = 50.0
    cam = bpy.data.objects.new("ScaleCam", cam_data)
    cam.location = (0.04, -0.78, 0.62)
    direction = Vector((-0.02, 0.02, 0.02)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    scene.camera = cam

    out_img = REPO_ROOT / "review" / "m1_scale_test.png"
    out_img.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)

    # Also build full 310 m line graybox overview & verify 310 m extent + placement module dimensions
    scene2 = reset_scene()
    mats2 = build_material_library()
    configure_render_engine(scene2, profile_name="draft", lighting_mode="lights_out")
    scene2.render.resolution_x = 1280
    scene2.render.resolution_y = 720
    scene2.cycles.samples = 18
    setup_world_and_hall_lighting(scene2, x_focus_m=150.0, lighting_mode="lights_out", span_m=170.0)
    setup_compositor(scene2)
    build_full_line(mats2, x_focus_m=155.0, span_m=170.0, include_neighbor_lines=True, aging_detail="lod", placement_detail="hero")

    # Verify placement module 04 footprint (1.00 x 2.23 x 1.45 m)
    pm_objs = [o for o in bpy.data.objects if o.name.startswith("Place_04_") and o.type == "MESH"]
    pm_min, pm_max = world_bbox(pm_objs)
    pm_dims = [round(pm_max.x - pm_min.x, 4), round(pm_max.y - pm_min.y, 4), round(pm_max.z - pm_min.z, 4)]

    # Verify conveyor span X extent (0.0 .. 310.0 m) & working height z = 0.90 m
    conv_objs = [o for o in bpy.data.objects if o.name.startswith("Conveyor_") and "_belt_" in o.name]
    c_min, c_max = world_bbox(conv_objs)
    line_dims = {
        "x_start_m": round(c_min.x, 4),
        "x_end_m": round(c_max.x, 4),
        "length_m": round(c_max.x - c_min.x, 4),
        "conveyor_top_z_m": round(c_max.z, 4),
    }

    # Wide 24 mm elevated camera looking down the 310 m dark factory line & receding parallel lines
    cam2_d = bpy.data.cameras.new("GrayboxWideCam")
    cam2_d.sensor_width = 36.0
    cam2_d.lens = 24.0
    cam2 = bpy.data.objects.new("GrayboxWideCam", cam2_d)
    cam2.location = (118.0, -9.5, 4.4)
    dir2 = Vector((168.0, 2.0, 1.1)) - cam2.location
    cam2.rotation_euler = dir2.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam2)
    scene2.camera = cam2

    out_wide = REPO_ROOT / "review" / "m1_graybox_line.png"
    scene2.render.filepath = str(out_wide)
    bpy.ops.render.render(write_still=True)

    report = {
        "phone_dims_m": phone_dims,
        "six_axis_base_m": base_dims,
        "placement_mod_dims_m": pm_dims,
        "line_dims": line_dims,
    }
    report_path = REPO_ROOT / "review" / "m1_scale_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("M1 SCALE REPORT:", json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    render_scale_test_and_verify()

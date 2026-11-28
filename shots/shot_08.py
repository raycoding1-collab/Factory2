"""Shot 08 (4 s): Final Test (49 stations) — Shielded RF-chamber pneumatic door closing,
camera AF/OIS ISO calibration lightbox, and glowing OLED display colorimetry test pattern.
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from build.utils import get_or_create_collection
from build.line_assembly import build_full_line
from build.conveyor import build_esd_pallet
from build.phone import build_phone_assembly
from anim.stations.testers import eval_rf_door_z
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        8, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=32.0,
    )
    refs = build_full_line(
        mats, x_focus_m=234.4, span_m=32.0,
        include_neighbor_lines=True, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    pal_h = float(spec["conveyor"]["pallet_height_m"])
    ft = refs["final_test"]
    rf_door = ft["rf_door"]
    cam_x = float(ft["cam_x"])
    disp_x = float(ft["disp_x"])
    rf_x = float(ft["rf_x"])

    col = get_or_create_collection("Shot08_FinalTestPhones")
    # Phone standing upright facing ISO camera AF calibration chart
    p_cam = build_phone_assembly("FinalTest_AFPhone", mats, col, location=(cam_x, -0.05, z_work + 0.09), detail="hero")
    p_cam["root"].rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    # Phone lying screen-up showing crisp lit OLED display colorimetry test pattern!
    build_esd_pallet("FinalTest_DispPallet", mats, col, location=(disp_x, 0.0, z_work))
    p_disp = build_phone_assembly(
        "FinalTest_DispPhone", mats, col, location=(disp_x, 0.0, z_work + pal_h + 0.0082),
        screen_mode="test_pattern", detail="hero",
    )
    p_disp["root"].rotation_euler = (math.pi, 0.0, 0.0)  # flip screen-up toward optical booth!

    door_z_closed = float(rf_door.location.z)
    fps = float(scene.render.fps)
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        dz = eval_rf_door_z(t_s, stroke_m=0.34)
        keyframe_object_loc(rf_door, (float(rf_door.location.x), float(rf_door.location.y), door_z_closed + dz), fr)

    # Smooth lateral dolly tracking past RF chamber door -> ISO AF calibration chart -> glowing OLED display test!
    create_motion_control_camera(
        scene,
        "Cam_Shot08",
        pos_start=(rf_x - 0.45, -1.85, z_work + 0.48),
        pos_end=(disp_x - 0.35, -1.55, z_work + 0.52),
        target_start=(rf_x + 0.35, 0.12, z_work + 0.28),
        target_end=(cam_x + 1.15, 0.16, z_work + 0.24),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=True,
    )
    return scene

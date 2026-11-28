"""Shot 09 (4 s): SIGNATURE AGING CHAMBER — Smooth cinematic dolly down the dark corridor flanked
by 2,400+ glowing smartphone OLED displays burning in at 45 C, with autonomous tray shuttle gliding ahead.
"""
from __future__ import annotations

import bpy
from build.line_assembly import build_full_line
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        9, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=24.0,
    )
    # Full 2,400+ glowing OLED phone racks enabled here!
    refs = build_full_line(
        mats, x_focus_m=265.0, span_m=24.0,
        include_neighbor_lines=False, aging_detail="hero", placement_detail="lod",
    )

    ag = refs["aging"]
    xc = float(ag["center_x"])
    shuttle = ag["shuttle"]
    fps = float(scene.render.fps)

    # Animate autonomous rack shuttle gliding down the glowing corridor
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        keyframe_object_loc(shuttle, (xc + 1.2 + t_s * 0.55, 0.0, 1.25), fr)

    # Symmetrical low-angle 24 mm dolly gliding right between the two walls of 2,400+ glowing phones!
    create_motion_control_camera(
        scene,
        "Cam_Shot09",
        pos_start=(xc - 5.4, 0.0, 1.22),
        pos_end=(xc - 1.2, 0.0, 1.32),
        target_start=(xc + 5.8, 0.0, 1.30),
        target_end=(xc + 6.5, 0.0, 1.30),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=False,
    )
    return scene

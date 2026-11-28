"""Shot 10 (4 s): Packaging & Exit — Finished boxed smartphones glide steadily out of the
x = 310.0 m exit optical gate at exact 6.0 s takt cadence while camera pulls back to wide hall finale.
"""
from __future__ import annotations

import bpy
from spec.loader import load_spec
from build.utils import get_or_create_collection
from build.line_assembly import build_full_line
from build.phone import build_retail_box
from anim.stations.testers import eval_exit_box_x, eval_agv_x
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        10, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=48.0,
    )
    refs = build_full_line(
        mats, x_focus_m=306.0, span_m=48.0,
        include_neighbor_lines=True, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    exit_x = float(spec["factory"]["line_length_m"])
    col = get_or_create_collection("Shot10_ExitBoxes")

    # 5 consecutive finished unbranded retail boxes spaced by exact 6.0 s takt!
    boxes = [build_retail_box(f"ExitBox_{i}", mats, col, location=(exit_x - i * 1.8, 0.0, z_work)) for i in range(-1, 4)]

    fps = float(scene.render.fps)
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        for slot_i, box in zip(range(-1, 4), boxes):
            # Box 0 crosses x=310.0 m at t=0.0 s, Box 1 approaches and crosses at t=6.0 s (exact 6.0 s takt!)
            bx = eval_exit_box_x(t_s + 2.0, slot_i)
            keyframe_object_loc(box, (bx, 0.0, z_work), fr)

    # Smooth pull-back from exit optical gate at x=310.0 m to wide dark-factory finale perspective
    create_motion_control_camera(
        scene,
        "Cam_Shot10",
        pos_start=(exit_x + 1.65, -2.05, 1.55),
        pos_end=(exit_x + 4.90, -4.60, 3.15),
        target_start=(exit_x - 0.8, 0.0, z_work + 0.10),
        target_end=(exit_x - 10.0, 1.4, 1.20),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=False,
    )
    return scene

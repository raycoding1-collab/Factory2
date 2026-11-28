"""Shot 01 (5 s): Establishing — Lights-out dark factory hall, 11 parallel lines receding into darkness,
5G AGVs gliding smoothly down the cyan-striped aisle, stack lights blinking. Slow crane up.
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from build.line_assembly import build_full_line
from anim.stations.testers import eval_agv_x
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        1, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=95.0,
    )
    refs = build_full_line(
        mats, x_focus_m=145.0, span_m=95.0,
        include_neighbor_lines=True, aging_detail="lod", placement_detail="lod",
    )

    fps = float(scene.render.fps)
    agvs = refs.get("agvs", [])
    agv_starts = [(agv, float(agv.location.x), 1.0 if i % 2 == 0 else -1.0) for i, agv in enumerate(agvs)]
    agv_y = float(load_spec()["factory"]["hall"]["agv_lane_offset_y_m"])

    # Animate AGVs gliding cleanly along the 5G logistics aisle
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        for agv, x0, direction in agv_starts:
            nx = eval_agv_x(t_s, x0, direction=direction)
            keyframe_object_loc(agv, (nx, agv_y, 0.0), fr)

    # Slow motion-control crane-up revealing parallel dark lines receding toward vanishing point
    create_motion_control_camera(
        scene,
        "Cam_Shot01",
        pos_start=(126.0, -4.6, 1.85),
        pos_end=(130.5, -5.2, 4.35),
        target_start=(168.0, 4.2, 1.35),
        target_end=(178.0, 7.5, 1.15),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=False,
    )
    return scene

"""Shot 05 (4 s): Board Test — 6-axis robot loads depaneled mainboard into 40-slot multi-channel
drawer tester, drawers slide smoothly shut via S-curve, and pass/busy test LEDs cascade across all 40 slots.
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec
from build.utils import get_or_create_collection
from build.line_assembly import build_full_line
from build.robots.six_axis import SixAxisRobotRig
from build.grippers import build_vacuum_gripper
from build.pcb import build_mainboard
from anim.ik_6axis import SixAxisParams, ik_6axis, tool_down_rotation
from anim.profiles import MultiAxisTrajectory
from anim.stations.testers import eval_board_drawer_y
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        5, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=28.0,
    )
    refs = build_full_line(
        mats, x_focus_m=68.0, span_m=28.0,
        include_neighbor_lines=True, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    col = get_or_create_collection("Shot05_BoardTestHero")

    # Place compact 6-axis loading robot beside rack 1 cabinet 0 (cabinet at x=66.2, y=0.95)
    r6 = SixAxisRobotRig("BT_Loader_6Axis", mats, col, location=(65.65, -0.35, z_work - 0.04), rotation_z_deg=65.0)
    vac = build_vacuum_gripper("BT_VacHead", mats, col, span_x=0.036, span_y=0.030)
    vac["root"].parent = r6.flange
    vac["root"].rotation_euler = (0.0, -math.pi * 0.5, 0.0)

    # Mainboard carried into the open drawer slot
    mb = build_mainboard("BT_CarriedBoard", mats, col, location=(0.0, 0.0, -0.070), detail="standard")
    mb.parent = vac["root"]

    p6 = SixAxisParams.from_spec()
    R_down = tool_down_rotation(0.0)
    q0 = ik_6axis((0.36, -0.14, 0.24), R_down, params=p6)
    q1 = ik_6axis((0.40, 0.12, 0.26), R_down, params=p6, prev_joints_deg=q0)
    q2 = ik_6axis((0.40, 0.12, 0.16), R_down, params=p6, prev_joints_deg=q1)
    q3 = ik_6axis((0.34, -0.16, 0.28), R_down, params=p6, prev_joints_deg=q2)

    v_r = tuple(v * 0.55 for v in p6.v_max)
    a_r = tuple(a * 0.45 for a in p6.a_max)
    j_r = tuple(j * 0.40 for j in p6.j_max)
    traj = MultiAxisTrajectory(6, q0)
    traj.add_move(q1, v_r, a_r, j_r, min_duration=0.45)
    traj.add_move(q2, v_r, a_r, j_r, min_duration=0.28)
    traj.add_dwell(0.12)
    traj.add_move(q3, v_r, a_r, j_r, min_duration=0.48)

    drawers = refs["board_test"]["drawers"]
    d_y0 = [float(d.location.y) for d in drawers]

    fps = float(scene.render.fps)
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        q, _, _ = traj.eval(t_s)
        r6.set_joints(tuple(float(v) for v in q), frame=fr)

        # Slide drawer 1 (middle drawer) smoothly shut after robot clears at t=1.15 s!
        for d_i, dr in enumerate(drawers):
            if d_i == 1:
                ext = eval_board_drawer_y(t_s, stroke_m=0.46)
                keyframe_object_loc(dr, (0.0, d_y0[d_i] + ext, float(dr.location.z)), fr)
            elif d_i == 2:
                ext = eval_board_drawer_y(t_s - 0.35, stroke_m=0.38)
                keyframe_object_loc(dr, (0.0, d_y0[d_i] + ext, float(dr.location.z)), fr)

    # 35 mm medium wide framing robot + 40-slot multi-drawer tester rack + cascading LEDs
    create_motion_control_camera(
        scene,
        "Cam_Shot05",
        pos_start=(64.3, -1.95, 1.55),
        pos_end=(65.6, -1.75, 1.38),
        target_start=(66.2, 0.45, 1.12),
        target_end=(66.3, 0.55, 1.18),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=True,
    )
    return scene

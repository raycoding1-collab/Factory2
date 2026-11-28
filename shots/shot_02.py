"""Shot 02 (4 s): Paste Printing & SPI — Squeegee pass across laser-cut stencil,
stencil lifts revealing crisp solder-paste bricks on PCB panel, cyan 3D SPI scan line sweeps across.
"""
from __future__ import annotations

import bpy
from spec.loader import load_spec, get_substation
from build.utils import get_or_create_collection
from build.line_assembly import build_full_line
from build.pcb import build_pcb_panel
from anim.stations.smt import eval_squeegee_y, eval_spi_scan_x
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        2, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=24.0,
    )
    refs = build_full_line(
        mats, x_focus_m=6.0, span_m=24.0,
        include_neighbor_lines=False, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    p_sub = get_substation("solder_printer")
    s_sub = get_substation("spi_3d")
    xp = 0.5 * (float(p_sub["x_start_m"]) + float(p_sub["x_end_m"]))
    xs = 0.5 * (float(s_sub["x_start_m"]) + float(s_sub["x_end_m"]))

    col = get_or_create_collection("Shot02_HeroBoards")
    # Bare PCB panel under stencil getting fresh solder paste bricks
    build_pcb_panel("PCB_PrintPanel", mats, col, location=(xp, 0.0, z_work), populated=False, solder_reflowed=False, detail="hero")
    # Freshly pasted PCB panel inside SPI scanner downstream
    build_pcb_panel("PCB_SPIPanel", mats, col, location=(xs, 0.0, z_work), populated=False, solder_reflowed=False, detail="hero")

    squeegee = refs["smt_printer"]["squeegee"]
    stencil = refs["smt_printer"]["stencil"]
    spi_head = refs["smt_printer"]["spi_head"]
    st_z0 = float(stencil.location.z)
    sq_z0 = float(squeegee.location.z)
    spi_z0 = float(spi_head.location.z)

    fps = float(scene.render.fps)
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        sq_y, st_lift = eval_squeegee_y(t_s)
        keyframe_object_loc(squeegee, (0.0, sq_y, sq_z0 + st_lift * 1.4), fr)
        keyframe_object_loc(stencil, (0.0, 0.0, st_z0 + st_lift), fr)
        sx = eval_spi_scan_x(t_s)
        keyframe_object_loc(spi_head, (sx, 0.0, spi_z0), fr)

    # Smooth tracking move from stencil squeegee pass toward SPI scan zone
    create_motion_control_camera(
        scene,
        "Cam_Shot02",
        pos_start=(xp - 0.36, -0.52, z_work + 0.34),
        pos_end=(xp + 0.28, -0.48, z_work + 0.28),
        target_start=(xp, -0.02, z_work + 0.02),
        target_end=(xp + 0.06, 0.02, z_work + 0.01),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=True,
    )
    return scene

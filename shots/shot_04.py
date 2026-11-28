"""Shot 04 (4 s): Reflow & AOI — Populated PCB panel enters warm 242 C SAC305 reflow tunnel,
4x slow-motion macro of solder paste wetting into bright molten fillets, then cyan AOI strobe flash.
"""
from __future__ import annotations

import math
import bpy
from spec.loader import load_spec, get_substation
from build.utils import get_or_create_collection
from build.line_assembly import build_full_line
from build.pcb import build_pcb_panel
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        4, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=22.0,
    )
    refs = build_full_line(
        mats, x_focus_m=29.0, span_m=22.0,
        include_neighbor_lines=False, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    r_sub = get_substation("reflow_oven")
    x_ent = float(r_sub["x_start_m"])

    col = get_or_create_collection("Shot04_ReflowBoard")
    # Board entering warm tunnel with animated solder wetting sheen (roughness 0.42 -> 0.08, metallic 0.72 -> 0.99!)
    pcb = build_pcb_panel(
        "PCB_ReflowHero", mats, col,
        location=(x_ent - 0.16, 0.0, z_work),
        populated=True, solder_reflowed=False, detail="hero",
    )

    # Animate solder paste roughness/metallic directly for SAC305 wetting transition!
    smat = mats["solder_paste_raw"]
    bsdf = smat.node_tree.nodes.get("Principled BSDF")
    rmap = next((n for n in smat.node_tree.nodes if n.type == "MAP_RANGE"), None)

    fps = float(scene.render.fps)
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        u = min(1.0, t_s / float(shot["duration_s"]))
        # Board glides steadily into the warm amber reflow tunnel
        keyframe_object_loc(pcb, (x_ent - 0.18 + u * 0.42, 0.0, z_work), fr)

        # Wetting transition over u in [0.25, 0.78] (solid paste -> liquid bright silver SAC305!)
        w = max(0.0, min(1.0, (u - 0.25) / 0.53))
        w_s = w * w * (3.0 - 2.0 * w)
        if bsdf is not None:
            bsdf.inputs["Metallic"].default_value = 0.72 + 0.27 * w_s
            bsdf.inputs["Metallic"].keyframe_insert("default_value", frame=fr)
        if rmap is not None:
            rmap.inputs["To Min"].default_value = 0.34 - 0.28 * w_s
            rmap.inputs["To Max"].default_value = 0.50 - 0.36 * w_s
            rmap.inputs["To Min"].keyframe_insert("default_value", frame=fr)
            rmap.inputs["To Max"].keyframe_insert("default_value", frame=fr)

    # 100 mm macro peering right into the glowing orange-amber reflow tunnel entrance
    create_motion_control_camera(
        scene,
        "Cam_Shot04",
        pos_start=(x_ent - 0.52, -0.34, z_work + 0.14),
        pos_end=(x_ent - 0.24, -0.26, z_work + 0.095),
        target_start=(x_ent - 0.04, 0.0, z_work + 0.015),
        target_end=(x_ent + 0.22, 0.0, z_work + 0.018),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=True,
    )
    return scene

"""Shot 03 (6 s): High-Speed Placement — Macro on 20-nozzle revolver head blurring at 96,000 cph
real speed (0.0..2.5 s), then ramping into 8x slow-motion macro of a 0201 metric passive placement (2.5..6.0 s).
"""
from __future__ import annotations

import bpy
from spec.loader import load_spec, get_substation
from build.utils import get_or_create_collection, make_beveled_box
from build.line_assembly import build_full_line
from build.pcb import build_pcb_panel
from anim.stations.smt import eval_placement_revolver
from shots.common import (
    init_shot_scene,
    create_motion_control_camera,
    keyframe_object_loc,
    keyframe_object_rot,
)


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        3, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=18.0,
    )
    refs = build_full_line(
        mats, x_focus_m=14.5, span_m=18.0,
        include_neighbor_lines=False, aging_detail="lod", placement_detail="hero",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    pm = refs["placement"]
    hero_mod = pm["hero_module"]
    xm = float(hero_mod.location.x)

    col = get_or_create_collection("Shot03_HeroPlacement")
    build_pcb_panel("PCB_PlacementHero", mats, col, location=(xm, 0.0, z_work), populated=True, solder_reflowed=False, detail="hero")

    # Hero 0201 metric component carried by active nozzle during 8x slow-mo placement
    c_sz = tuple(float(v) for v in spec["phone"]["mainboard"]["passive_0201_m"])
    # Slightly enlarged macro visibility proxy (0402 ceramic visual size) right under nozzle tip
    chip = make_beveled_box(
        "Hero_0201_Passive", (c_sz[0] * 2.5, c_sz[1] * 2.5, c_sz[2] * 2.5),
        location=(0.0, 0.0, -0.044), bevel=0.00005, segments=1,
        material=mats["smd_ceramic"], collection=col,
    )
    chip.parent = pm["active_nozzle_1"]

    gantry_1 = pm["gantry_1"]
    head_1 = pm["head_1"]
    rotor_1 = pm["rotor_1"]
    noz_1 = pm["active_nozzle_1"]
    gantry_2 = pm["gantry_2"]
    rotor_2 = pm["rotor_2"]

    noz_x0, noz_y0, noz_z0 = float(noz_1.location.x), float(noz_1.location.y), float(noz_1.location.z)
    h1_z0 = float(head_1.location.z)
    g1_z0 = float(gantry_1.location.z)

    split_s = float(shot["slowmo_split_s"])
    sm_fac = float(shot["slowmo_factor"])
    fps = float(scene.render.fps)

    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_film = (fr - 1) / fps
        # Exact piecewise time mapping: 1x real speed before split_s, 8x slow motion after split_s!
        if t_film <= split_s:
            t_sim = t_film
        else:
            t_sim = split_s + (t_film - split_s) / sm_fac

        st1 = eval_placement_revolver(t_sim)
        st2 = eval_placement_revolver(t_sim + 0.037)  # 180 deg phase offset on 2nd gantry

        keyframe_object_loc(gantry_1, (-0.04 + st1["gantry_x"], 0.0, g1_z0), fr)
        keyframe_object_loc(head_1, (0.0, st1["gantry_y"], h1_z0), fr)
        keyframe_object_rot(rotor_1, (0.0, 0.0, st1["rotor_rad"]), fr)
        keyframe_object_loc(noz_1, (noz_x0, noz_y0, noz_z0 + st1["nozzle_z"]), fr)

        keyframe_object_loc(gantry_2, (0.20 + st2["gantry_x"] * 0.6, 0.0, g1_z0), fr)
        keyframe_object_rot(rotor_2, (0.0, 0.0, -st2["rotor_rad"]), fr)

    # 100 mm macro camera at f/11 (razor-sharp depth of field across revolver nozzles & PCB pads!)
    create_motion_control_camera(
        scene,
        "Cam_Shot03",
        pos_start=(xm - 0.34, -0.44, z_work + 0.19),
        pos_end=(xm - 0.22, -0.34, z_work + 0.13),
        target_start=(xm - 0.02, 0.0, z_work + 0.055),
        target_end=(xm - 0.01, 0.0, z_work + 0.030),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=True,
    )
    return scene

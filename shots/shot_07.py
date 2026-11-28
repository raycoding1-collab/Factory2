"""Shot 07 (3 s): Leak Test & Cosmetic Inspection under precision optical dome light."""
from __future__ import annotations

import bpy
from spec.loader import load_spec
from build.utils import get_or_create_collection
from build.line_assembly import build_full_line
from build.conveyor import build_esd_pallet
from build.phone import build_phone_assembly
from anim.profiles import plan_scurve
from shots.common import init_shot_scene, create_motion_control_camera, keyframe_object_loc


def build_shot(
    profile_name: str = "review",
    lighting_mode: str | None = None,
    threads: int | None = None,
    fps_override: int | None = None,
    samples_override: int | None = None,
) -> bpy.types.Scene:
    scene, mats, shot = init_shot_scene(
        7, profile_name=profile_name, lighting_mode=lighting_mode,
        threads=threads, fps_override=fps_override, samples_override=samples_override,
        span_m=28.0,
    )
    refs = build_full_line(
        mats, x_focus_m=192.0, span_m=28.0,
        include_neighbor_lines=True, aging_detail="lod", placement_detail="lod",
    )

    spec = load_spec()
    z_work = float(spec["conveyor"]["working_height_m"])
    pal_h = float(spec["conveyor"]["pallet_height_m"])
    xd = float(refs["checks"]["dome_x"])

    col = get_or_create_collection("Shot07_CosmeticPhone")
    pal = build_esd_pallet("Cosmetic_Pallet", mats, col, location=(xd - 0.28, 0.0, z_work))
    phone = build_phone_assembly("Cosmetic_Phone", mats, col, location=(0.0, 0.0, pal_h), detail="hero")
    phone["root"].parent = pal

    # Smooth S-curve index of assembled flagship smartphone right into the illuminated dome AOI!
    prof = plan_scurve(0.28, v_max=0.35, a_max=1.8, j_max=18.0)
    fps = float(scene.render.fps)
    for fr in range(scene.frame_start, scene.frame_end + 1):
        t_s = (fr - 1) / fps
        p, _, _, _ = prof.eval(max(0.0, t_s - 0.15))
        keyframe_object_loc(pal, (xd - 0.28 + p, 0.0, z_work), fr)

    # 50 mm detail push-in showing bright cleanroom dome reflections gliding across glass back & camera visor
    create_motion_control_camera(
        scene,
        "Cam_Shot07",
        pos_start=(xd - 0.56, -0.78, z_work + 0.22),
        pos_end=(xd - 0.28, -0.52, z_work + 0.16),
        target_start=(xd - 0.06, 0.0, z_work + 0.05),
        target_end=(xd, 0.0, z_work + 0.04),
        lens_mm=float(shot["focal_mm"]),
        fstop=float(shot["fstop"]),
        use_dof=True,
    )
    return scene
